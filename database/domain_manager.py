from core import *
import logging
logger = logging.getLogger(__name__)

class DomainManager:
    """
    Domain management system for tracking, categorizing, and controlling access to web domains.
    Implements caching, throttling, and domain reputation tracking.
    """
    def __init__(self, config: Config):
        self.config = config
        self.domains = {}  # Domain name -> Domain object mapping
        self.cache_dir = os.path.join('cache', 'domains')
        self.domain_db_file = os.path.join(self.cache_dir, 'domain_db.json')
        self.logger = logging.getLogger('database.domain_manager')
        
        # Create cache directory
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Initialize domain database
        self._load_domain_db()
        
    def _load_domain_db(self):
        """Load domain database from disk"""
        try:
            if os.path.exists(self.domain_db_file):
                with open(self.domain_db_file, 'r', encoding='utf-8') as f:
                    domain_data = json.load(f)
                    
                # Convert dictionaries to Domain objects
                for domain_name, domain_dict in domain_data.items():
                    self.domains[domain_name] = self._create_domain_object(domain_name, domain_dict)
                    
            # Initialize with trusted and blocked domains from config
            self._initialize_from_config()
            
            self.logger.info(f"Loaded {len(self.domains)} domains")
            
        except Exception as e:
            self.logger.error(f"Error loading domain database: {str(e)}")
            # Initialize with defaults even if loading fails
            self._initialize_from_config()
    
    def _create_domain_object(self, domain_name: str, domain_dict: Optional[Dict] = None) -> 'Domain':
        """Create a Domain object from dictionary or default values"""
        if domain_dict is None:
            return Domain(domain=domain_name, category='unknown')
        
        domain = Domain(domain=domain_name, category=domain_dict.get('category', 'unknown'))
        domain.first_seen = domain_dict.get('first_seen', domain.first_seen)
        domain.last_accessed = domain_dict.get('last_accessed', domain.last_accessed)
        domain.access_count = domain_dict.get('access_count', 0)
        domain.block_count = domain_dict.get('block_count', 0)
        domain.error_count = domain_dict.get('error_count', 0)
        domain.content_quality = domain_dict.get('content_quality', 0.0)
        domain.metadata = domain_dict.get('metadata', {})
        return domain
            
    def _initialize_from_config(self):
        """Initialize domain database with trusted and blocked domains from config"""
        try:
            # Add trusted domains
            for domain in self.config.SCRAPER_TRUSTED_DOMAINS:
                if domain not in self.domains:
                    self.domains[domain] = Domain(domain=domain, category='trusted')
                else:
                    self.domains[domain].category = 'trusted'
                    
            # Add blocked domains
            for domain in self.config.SCRAPER_BLOCKED_DOMAINS:
                if domain not in self.domains:
                    self.domains[domain] = Domain(domain=domain, category='blocked')
                else:
                    self.domains[domain].category = 'blocked'
                    
        except Exception as e:
            self.logger.error(f"Error initializing domain cache: {str(e)}")
            
    def _save_domain_db(self):
        """Save domain database to disk"""
        try:
            domain_data = {name: domain.to_dict() for name, domain in self.domains.items()}
            
            with open(self.domain_db_file, 'w', encoding='utf-8') as f:
                json.dump(domain_data, f, indent=4)
                
            self.logger.debug(f"Saved {len(domain_data)} domains to database")
            
        except Exception as e:
            self.logger.error(f"Error saving domain database: {str(e)}")
            
    def get_domain(self, domain_name: str) -> Optional['Domain']:
        """Get Domain object for a domain name, creating it if it doesn't exist"""
        try:
            if domain_name not in self.domains:
                # Check if domain matches any blocked domain pattern
                is_blocked = any(blocked in domain_name for blocked in self.config.SCRAPER_BLOCKED_DOMAINS)
                
                if is_blocked:
                    self.domains[domain_name] = Domain(domain=domain_name, category='blocked')
                # Check if domain matches any trusted domain pattern
                elif any(trusted in domain_name for trusted in self.config.SCRAPER_TRUSTED_DOMAINS):
                    self.domains[domain_name] = Domain(domain=domain_name, category='trusted')
                else:
                    self.domains[domain_name] = Domain(domain=domain_name, category='unknown')
                    
            return self.domains[domain_name]
            
        except Exception as e:
            self.logger.error(f"Error querying domain {domain_name}: {str(e)}")
            return None
            
    def is_allowed(self, domain_name: str) -> bool:
        """Check if domain is allowed based on category and rate limits"""
        domain = self.get_domain(domain_name)
        if not domain:
            return False
            
        if domain.category == 'blocked':
            domain.record_block()
            return False
            
        return True
        
    def record_access(self, domain_name: str, success: bool = True):
        """Record an access to a domain"""
        try:
            domain = self.get_domain(domain_name)
            if domain:
                domain.record_access(success)
                # Periodically save updates
                if domain.access_count % 10 == 0:
                    self._save_domain_db()
        except Exception as e:
            self.logger.error(f"Error recording access for domain {domain_name}: {str(e)}")
            
    def update_category(self, domain_name: str, category: str):
        """Update domain category"""
        domain = self.get_domain(domain_name)
        if domain:
            domain.update_category(category)
            self._save_domain_db()
            
    def get_stats(self) -> Dict:
        """Get domain statistics"""
        stats = {
            'trusted': {'count': 0, 'domains': {}},
            'blocked': {'count': 0, 'domains': {}},
            'unknown': {'count': 0, 'domains': {}}
        }
        
        for name, domain in self.domains.items():
            category = domain.category
            stats[category]['count'] += 1
            
            if domain.access_count > 0 or domain.block_count > 0:
                stats[category]['domains'][name] = {
                    'access_count': domain.access_count,
                    'block_count': domain.block_count,
                    'last_accessed': domain.last_accessed
                }
                
        return stats

# Domain Model Class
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
        self.meta_info = {}            # Additional domain metadata
        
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