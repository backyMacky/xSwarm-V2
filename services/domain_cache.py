from core import *
import logging
logger = logging.getLogger(__name__)

"""
DomainCache Module
==================

Overview:
    The DomainCache class provides an enhanced domain-aware caching system with Time-to-Live (TTL) and domain filtering capabilities. It is designed to store and retrieve cached content from web scraping activities while enforcing domain-specific rules (trusted, blocked, or unknown) and implementing rate limiting for unknown domains.

Features:
    - Domain Categorization: Categorizes domains as trusted, blocked, or unknown based on predefined lists.
    - Caching with TTL: Each cached entry is associated with a timestamp. A default TTL of 48 hours is enforced.
    - Access Control: Determines if a URL is allowed to be cached by enforcing domain rules and rate limiting for unknown domains.
    - Metrics and Reporting: Provides comprehensive metrics on cache usage including the total number of cached URLs, cache size, and per-domain hit/block statistics.
    - Cleanup: Supports removal of expired cache entries to keep the cache in an optimal state.

Configuration Requirements:
    The configuration object (config) must include:
      - SCRAPER_TRUSTED_DOMAINS: list of trusted domains.
      - SCRAPER_BLOCKED_DOMAINS: list of blocked domains.
      - SCRAPER_RATE_LIMIT_DELAY: delay (in seconds) for rate limiting unknown domains.

Usage Example:
    from services.domain_cache import DomainCache
    from config_module import Config

    config = Config(
        SCRAPER_TRUSTED_DOMAINS=['example.com', 'trusted.com'],
        SCRAPER_BLOCKED_DOMAINS=['blocked.com'],
        SCRAPER_RATE_LIMIT_DELAY=60  # in seconds
    )

    cache = DomainCache(config)
    url = "https://www.example.com/data"
    content = {"data": "sample content"}
    cache.set(url, content)

    cached_content = cache.get(url)
    if cached_content:
        print("Cached content:", cached_content)
    else:
        print("No valid cache or cache expired.")

    metrics = cache.get_domain_metrics()
    print("Cache Metrics:", metrics)

    cache.cleanup()
"""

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
        """Categorize domain as trusted, blocked, or unknown."""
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
            self.domain_stats['blocked'][domain]['blocks'] += 1
            self._save_json(self.domain_stats_file, self.domain_stats)
            return False, f"Domain {domain} is blocked"
            
        if category == 'unknown':
            if domain not in self.domain_stats['unknown']:
                self.domain_stats['unknown'][domain] = {'hits': 0, 'blocks': 0}
            
            # Implement rate limiting for unknown domains
            last_access = self.index.get('domains', {}).get(domain, {}).get('last_accessed')
            if last_access:
                last_time = datetime.fromisoformat(last_access)
                if datetime.now() - last_time < timedelta(seconds=self.config.SCRAPER_RATE_LIMIT_DELAY):
                    self.domain_stats['unknown'][domain]['blocks'] += 1
                    self._save_json(self.domain_stats_file, self.domain_stats)
                    return False, f"Rate limit exceeded for {domain}"
                    
        return True, "Allowed"

    def get(self, url: str) -> Optional[Dict]:
        """
        Get cached content with TTL and domain validation.
        """
        allowed, reason = self.is_allowed(url)
        if not allowed:
            self.logger.warning(f"Cache access denied: {reason}")
            return None
            
        domain = urlparse(url).netloc
        url_hash = hashlib.md5(url.encode()).hexdigest()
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
                self.domain_stats[category][domain]['hits'] += 1
                self._save_json(self.domain_stats_file, self.domain_stats)
                
                return cached['content']
                
        except Exception as e:
            self.logger.error(f"Error reading cache for {url}: {str(e)}")
            
        return None

    def set(self, url: str, content: Any):
        """
        Cache content with domain tracking.
        """
        allowed, reason = self.is_allowed(url)
        if not allowed:
            self.logger.warning(f"Cache storage denied: {reason}")
            return
            
        domain = urlparse(url).netloc
        url_hash = hashlib.md5(url.encode()).hexdigest()
        cache_path = os.path.join(self.cache_dir, f"{url_hash}.json")
        
        try:
            # Update cache
            cache_data = {
                'content': content,
                'timestamp': datetime.now().isoformat(),
                'domain': domain,
                'url': url
            }
            
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=4)
            
            # Update domain index
            if domain not in self.index.get('domains', {}):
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
        """
        if max_age is None:
            max_age = self.default_ttl
            
        try:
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
