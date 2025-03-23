from core import *
import logging
logger = logging.getLogger(__name__)

# Import the DomainManager if needed
try:
    from database.domain_manager import DomainManager, Domain
except ImportError:
    # Define the Domain class here as fallback if import fails
    class Domain:
        """
        Domain model class for storing domain information and access patterns.
        """
        def __init__(self, domain: str, category: str = 'unknown'):
            self.domain = domain           # The domain name (e.g., example.com)
            self.category = category       # Category: 'trusted', 'blocked', or 'unknown'
            self.first_seen = datetime.now().isoformat()
            self.last_accessed = datetime.now().isoformat()
            self.access_count = 0
            self.block_count = 0
            self.error_count = 0
            self.content_quality = 0.0     # Quality score 0-1
            self.metadata = {}             # Additional domain metadata

        def record_access(self, success: bool = True):
            """Record an access attempt to this domain"""
            self.last_accessed = datetime.now().isoformat()
            if success:
                self.access_count += 1
            else:
                self.error_count += 1

        def record_block(self):
            """Record a blocked access attempt"""
            self.block_count += 1
            self.last_accessed = datetime.now().isoformat()

        def update_category(self, category: str):
            """Update domain category"""
            if category in ['trusted', 'blocked', 'unknown']:
                self.category = category
            else:
                raise ValueError(f"Invalid category: {category}. Must be 'trusted', 'blocked', or 'unknown'")

        def to_dict(self) -> dict:
            """Convert to dictionary for serialization"""
            return {
                'domain': self.domain,
                'category': self.category,
                'first_seen': self.first_seen,
                'last_accessed': self.last_accessed,
                'access_count': self.access_count,
                'block_count': self.block_count,
                'error_count': self.error_count,
                'content_quality': self.content_quality,
                'metadata': self.metadata
            }


    @classmethod
    def from_dict(cls, data: dict) -> 'Domain':
        """Create Domain instance from dictionary"""
        domain = cls(data['domain'], data.get('category', 'unknown'))
        domain.first_seen = data.get('first_seen', domain.first_seen)
        domain.last_accessed = data.get('last_accessed', domain.last_accessed)
        domain.access_count = data.get('access_count', 0)
        domain.block_count = data.get('block_count', 0)
        domain.error_count = data.get('error_count', 0)
        domain.content_quality = data.get('content_quality', 0.0)
        domain.metadata = data.get('metadata', {})
        return domain

class DomainCache:
    """Enhanced domain-aware caching system with TTL and domain filtering."""
    
    def __init__(self, config: Config):
        self.config = config
        self.cache_dir = 'cache'
        self.index_file = os.path.join(self.cache_dir, 'domain_index.json')
        self.domain_stats_file = os.path.join(self.cache_dir, 'domain_stats.json')
        self.default_ttl = timedelta(hours=48)
        self.logger = logging.getLogger(__name__)
    
        # Create cache directory structure
        os.makedirs(self.cache_dir, exist_ok=True)

        # Initialize Redis if available in config
        self.redis = getattr(config, 'redis', None)
        if self.redis and self.redis.ping():
            self.logger.info("Redis cache enabled for domain cache")
        else:
            self.logger.info("Redis not available, using file-based cache")

        # Try to load the domain manager
        try:
            from database.domain_manager import DomainManager
            self.domain_manager = DomainManager(config)
            self.logger.info("Successfully initialized DomainManager")
        except ImportError:
            self.domain_manager = None
            self.logger.warning("DomainManager not available, using fallback domain tracking")

        # Load or initialize cache index and domain stats
        self.index = self._load_json(self.index_file, {'urls': {}, 'domains': {}})
        self.domain_stats = self._load_json(self.domain_stats_file, {
            'trusted': {domain: {'hits': 0} for domain in config.SCRAPER_TRUSTED_DOMAINS},
            'blocked': {domain: {'blocks': 0} for domain in config.SCRAPER_BLOCKED_DOMAINS},
            'unknown': {}
        })


    def _load_json(self, filepath: str, default: dict) -> dict:
        """Load JSON file with fallback to default."""
        try:
            if os.path.exists(filepath):
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            self.logger.error(f"Error loading {filepath}: {str(e)}")
        return default

    def _save_json(self, filepath: str, data: dict):
        """Save data to JSON file with error handling."""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            self.logger.error(f"Error saving {filepath}: {str(e)}")

    def get_domain_category(self, domain: str) -> str:
        """Categorize domain as trusted, blocked, or unknown using database."""
        try:
            from database.connection import SessionLocal
            from database.models import Domain as DomainModel
            
            db = SessionLocal()
            try:
                db_domain = db.query(DomainModel).filter(DomainModel.domain_name == domain).first()
                
                if db_domain:
                    if db_domain.is_trusted:
                        return 'trusted'
                    elif db_domain.is_blocked:
                        return 'blocked'
                    return 'unknown'
            finally:
                db.close()
        except Exception as e:
            self.logger.error(f"Error getting domain category from database: {str(e)}")
        
        # Fallback to config-based categorization
        if domain in self.config.SCRAPER_TRUSTED_DOMAINS:
            return 'trusted'
        if domain in self.config.SCRAPER_BLOCKED_DOMAINS:
            return 'blocked'
        return 'unknown'


    def is_allowed(self, url: str) -> tuple[bool, str]:
        """
        Check if URL is allowed based on domain rules.
        Returns (allowed, reason).
        """
        domain = urlparse(url).netloc
        category = self.get_domain_category(domain)
        
        if category == 'blocked':
            # Update domain stats
            if domain not in self.domain_stats['blocked']:
                self.domain_stats['blocked'][domain] = {'blocks': 0}
            self.domain_stats['blocked'][domain]['blocks'] += 1
            self._save_json(self.domain_stats_file, self.domain_stats)
            
            # Use domain manager if available
            if self.domain_manager:
                self.domain_manager.record_access(domain, success=False)
                
            return False, f"Domain {domain} is blocked"
            
        if category == 'unknown':
            if domain not in self.domain_stats['unknown']:
                self.domain_stats['unknown'][domain] = {'hits': 0, 'blocks': 0}
            
            # Implement rate limiting for unknown domains
            last_access = self.index.get('domains', {}).get(domain, {}).get('last_accessed')
            if last_access:
                try:
                    last_time = datetime.fromisoformat(last_access)
                    if datetime.now() - last_time < timedelta(seconds=self.config.SCRAPER_RATE_LIMIT_DELAY):
                        self.domain_stats['unknown'][domain]['blocks'] = self.domain_stats['unknown'][domain].get('blocks', 0) + 1
                        self._save_json(self.domain_stats_file, self.domain_stats)
                        return False, f"Rate limit exceeded for {domain}"
                except:
                    pass
                    
        return True, "Allowed"

    def get(self, url: str) -> Optional[Dict]:
        """
        Get cached content with TTL and domain validation.
        Uses Redis if available, falling back to file system cache.
        """
        allowed, reason = self.is_allowed(url)
        if not allowed:
            self.logger.warning(f"Cache access denied: {reason}")
            return None

        domain = urlparse(url).netloc
        url_hash = hashlib.md5(url.encode()).hexdigest()

        # Try Redis cache first if available
        if self.redis:
            cache_key = self.redis.generate_key('domain_cache', url)
            cached_data, hit = self.redis.get(cache_key)

            if hit:
                # Update stats
                category = self.get_domain_category(domain)
                if domain not in self.domain_stats[category]:
                    self.domain_stats[category][domain] = {'hits': 0}
                self.domain_stats[category][domain]['hits'] += 1
                self._save_json(self.domain_stats_file, self.domain_stats)

                # Update domain manager if available
                if self.domain_manager:
                    self.domain_manager.record_access(domain, success=True)

                return cached_data

        # Fall back to file cache
        cache_path = os.path.join(self.cache_dir, f"{url_hash}.json")

        try:
            if os.path.exists(cache_path):
                with open(cache_path, 'r', encoding='utf-8') as f:
                    cached = json.load(f)

                # Check TTL
                cached_time = datetime.fromisoformat(cached['timestamp'])
                if datetime.now() - cached_time > self.default_ttl:
                    self.logger.info(f"Cache expired for {url}")
                    return None

                # Update stats
                category = self.get_domain_category(domain)
                if domain not in self.domain_stats[category]:
                    self.domain_stats[category][domain] = {'hits': 0}
                self.domain_stats[category][domain]['hits'] += 1
                self._save_json(self.domain_stats_file, self.domain_stats)

                # Update domain manager if available
                if self.domain_manager:
                    self.domain_manager.record_access(domain, success=True)

                # Store in Redis for next time if Redis available
                if self.redis:
                    cache_key = self.redis.generate_key('domain_cache', url)
                    self.redis.set(
                        cache_key, 
                        cached['content'], 
                        data_type='domain_info'
                    )

                return cached['content']

        except Exception as e:
            self.logger.error(f"Error reading cache for {url}: {str(e)}")

        return None


    def set(self, url: str, content: Any):
        """
        Cache content with domain tracking.
        Stores in Redis if available, and always stores in file system for backup.
        """
        allowed, reason = self.is_allowed(url)
        if not allowed:
            self.logger.warning(f"Cache storage denied: {reason}")
            return

        domain = urlparse(url).netloc
        url_hash = hashlib.md5(url.encode()).hexdigest()
        cache_path = os.path.join(self.cache_dir, f"{url_hash}.json")

        try:
            # Store in Redis if available
            if self.redis:
                cache_key = self.redis.generate_key('domain_cache', url)
                self.redis.set(
                    cache_key, 
                    content, 
                    data_type='domain_info'
                )

            # Always update file cache as backup
            cache_data = {
                'content': content,
                'timestamp': datetime.now().isoformat(),
                'domain': domain,
                'url': url
            }

            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=4)

            # Update domain index
            if 'domains' not in self.index:
                self.index['domains'] = {}

            if domain not in self.index['domains']:
                self.index['domains'][domain] = {
                    'first_seen': datetime.now().isoformat(),
                    'urls': []
                }

            domain_entry = self.index['domains'][domain]
            domain_entry['last_accessed'] = datetime.now().isoformat()
            if url not in domain_entry['urls']:
                domain_entry['urls'].append(url)

            self.index['urls'][url] = url_hash
            self._save_json(self.index_file, self.index)

            # Update domain stats
            category = self.get_domain_category(domain)
            if category == 'unknown' and domain not in self.domain_stats['unknown']:
                self.domain_stats['unknown'][domain] = {'hits': 0, 'blocks': 0}
            self._save_json(self.domain_stats_file, self.domain_stats)

        except Exception as e:
            self.logger.error(f"Error caching {url}: {str(e)}")

    def get_domain_metrics(self) -> Dict:
        """
        Get comprehensive domain and caching metrics.
        """
        metrics = {
            'domains': {
                'trusted': len(self.config.SCRAPER_TRUSTED_DOMAINS),
                'blocked': len(self.config.SCRAPER_BLOCKED_DOMAINS),
                'unknown': len(self.domain_stats['unknown'])
            },
            'cache': {
                'total_urls': len(self.index['urls']),
                'size_bytes': sum(
                    os.path.getsize(os.path.join(self.cache_dir, f"{h}.json"))
                    for h in self.index['urls'].values()
                    if os.path.exists(os.path.join(self.cache_dir, f"{h}.json"))
                )
            },
            'stats': {
                'trusted': {
                    domain: {'hits': stats['hits']}
                    for domain, stats in self.domain_stats['trusted'].items()
                },
                'blocked': {
                    domain: {'blocks': stats['blocks']}
                    for domain, stats in self.domain_stats['blocked'].items()
                },
                'unknown': self.domain_stats['unknown']
            }
        }
        
        return metrics

    def cleanup(self, max_age: timedelta = None):
        """
        Clean up expired cache entries.
        Cleans both Redis and file-based caches.
        """
        if max_age is None:
            max_age = self.default_ttl
                
        try:
            # Clean up Redis cache if available
            if self.redis:
                # We can't easily find expired keys in Redis as it handles TTL automatically
                # However, we can invalidate patterns that might be problematic
                self.redis.invalidate_pattern('domain_cache:*stale*')
            
            # Clean up file cache
            current_time = datetime.now()
            expired_urls = []
            
            # Find expired entries
            for url, url_hash in self.index['urls'].items():
                cache_path = os.path.join(self.cache_dir, f"{url_hash}.json")
                
                try:
                    if os.path.exists(cache_path):
                        with open(cache_path, 'r', encoding='utf-8') as f:
                            cached = json.load(f)
                        cached_time = datetime.fromisoformat(cached['timestamp'])
                        
                        if current_time - cached_time > max_age:
                            expired_urls.append(url)
                            os.remove(cache_path)
                            
                            # Also invalidate from Redis if available
                            if self.redis:
                                cache_key = self.redis.generate_key('domain_cache', url)
                                self.redis.invalidate(cache_key)
                except Exception as e:
                    self.logger.error(f"Error checking cache file {cache_path}: {str(e)}")
                    expired_urls.append(url)
                        
            # Update index
            for url in expired_urls:
                domain = urlparse(url).netloc
                url_hash = self.index['urls'].pop(url)
                
                if domain in self.index['domains']:
                    if url in self.index['domains'][domain]['urls']:
                        self.index['domains'][domain]['urls'].remove(url)
                        
                    if not self.index['domains'][domain]['urls']:
                        del self.index['domains'][domain]
                        
            self._save_json(self.index_file, self.index)
            
            self.logger.info(f"Cleaned up {len(expired_urls)} expired cache entries")
            
        except Exception as e:
            self.logger.error(f"Error during cache cleanup: {str(e)}")