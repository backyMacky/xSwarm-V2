# Create a hooks system to invalidate Redis cache when database changes
import logging
from sqlalchemy import event
from database.models import Domain, Agent, SystemSetting
from database.connection import engine
from services.redis_manager import RedisManager
# Setup logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def setup_cache_invalidation_hooks():
    """Setup hooks to invalidate Redis cache on database changes"""
    # Get Redis instance
    redis = RedisManager.get_instance()
    if not redis:
        return
    
    # Hook for Domain changes
    @event.listens_for(Domain, 'after_update')
    def invalidate_domain_cache(mapper, connection, target):
        """Invalidate domain-related cache entries when domain is updated"""
        domain = target.domain_name
        redis.invalidate_pattern(f"domain_cache:*{domain}*")
        redis.invalidate_pattern(f"webscraper:*{domain}*")
    
    # Hook for Agent changes
    @event.listens_for(Agent, 'after_update')
    def invalidate_agent_cache(mapper, connection, target):
        """Invalidate agent-related cache entries when agent is updated"""
        agent_name = target.name
        redis.invalidate_pattern(f"agent:{agent_name}:*")
    
    # Hook for SystemSetting changes
    @event.listens_for(SystemSetting, 'after_update')
    def invalidate_setting_cache(mapper, connection, target):
        """Invalidate setting-related cache entries when setting is updated"""
        setting_key = target.setting_key
        redis.invalidate_pattern(f"config:*{setting_key}*")
        
    logger.info("Cache invalidation hooks setup complete")