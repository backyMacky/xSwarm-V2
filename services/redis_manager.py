"""
Redis Connection Manager for xSwarm Application

This module provides Redis connection pooling and caching functionality.
It handles connection management, error recovery, and cache operations with TTL policies.
"""

import json
import logging
import hashlib
import time
from typing import Any, Dict, List, Optional, Tuple, Union
from datetime import datetime, timedelta

import redis
from redis.connection import ConnectionPool
from redis.exceptions import RedisError, ConnectionError

# Configure logging
logger = logging.getLogger(__name__)

class RedisManager:
    """
    Redis connection and caching manager with connection pooling,
    automatic reconnection, and TTL policies.
    """
    # Default TTL values in seconds
    DEFAULT_TTL = 3600  # 1 hour
    TTL_POLICIES = {
        'web_content': 86400,      # 24 hours for web content
        'financial_data': 3600,    # 1 hour for financial data
        'keyword_analysis': 43200, # 12 hours for keyword analysis
        'domain_info': 86400 * 7,  # 7 days for domain information
        'system_settings': 86400,  # 24 hours for system settings
        'user_settings': 86400 * 30, # 30 days for user settings
    }

    # Metrics tracking
    _metrics = {
        'hits': 0,
        'misses': 0,
        'errors': 0,
        'total_requests': 0,
        'last_error': None,
        'connection_failures': 0,
        'last_connection_attempt': None
    }

    _instance = None
    _connection_pool = None

    @classmethod
    def get_instance(cls, **kwargs):
        """
        Get singleton instance of RedisManager with connection pooling.
        
        Args:
            **kwargs: Redis connection parameters (host, port, db, etc.)
            
        Returns:
            RedisManager: Singleton instance
        """
        if cls._instance is None:
            cls._instance = cls(**kwargs)
        return cls._instance

    def __init__(self, host='localhost', port=6379, db=0, 
                 password=None, socket_timeout=5, **kwargs):
        """
        Initialize Redis manager with connection pooling.
        
        Args:
            host (str): Redis host
            port (int): Redis port
            db (int): Redis database number
            password (str, optional): Redis password
            socket_timeout (int): Socket timeout in seconds
            **kwargs: Additional Redis connection parameters
        """
        # Remove 'ssl' parameter if present to avoid compatibility issues
        if 'ssl' in kwargs:
            # Log the removal but don't error
            logger.warning("'ssl' parameter removed from Redis connection parameters to ensure compatibility")
            kwargs.pop('ssl')
            
        self.connection_params = {
            'host': host,
            'port': port,
            'db': db,
            'password': password,
            'socket_timeout': socket_timeout,
            **kwargs
        }
        self._create_pool()
        
        # Internal state
        self._healthy = True
        self._last_health_check = time.time()
        self._health_check_interval = 60  # seconds
        
    def _create_pool(self):
        """Create a new connection pool with current parameters"""
        try:
            RedisManager._connection_pool = ConnectionPool(**self.connection_params)
            RedisManager._metrics['last_connection_attempt'] = datetime.now().isoformat()
            logger.info(f"Redis connection pool created: {self.connection_params['host']}:{self.connection_params['port']}")
            return True
        except Exception as e:
            RedisManager._metrics['connection_failures'] += 1
            RedisManager._metrics['last_error'] = str(e)
            logger.error(f"Failed to create Redis connection pool: {str(e)}")
            return False

    def _get_redis(self):
        """
        Get Redis client from the connection pool with health check.
        
        Returns:
            redis.Redis: Redis client or None if connection fails
        """
        # Check if we need to recreate the pool
        current_time = time.time()
        if (not self._healthy and 
            current_time - self._last_health_check > self._health_check_interval):
            logger.info("Attempting to recreate Redis connection pool after previous failure")
            self._create_pool()
            self._last_health_check = current_time
        
        if RedisManager._connection_pool is None:
            return None
            
        try:
            return redis.Redis(connection_pool=RedisManager._connection_pool)
        except Exception as e:
            logger.error(f"Failed to get Redis client: {str(e)}")
            return None

    def ping(self) -> bool:
        """
        Check Redis connection status.
        
        Returns:
            bool: True if Redis is responsive, False otherwise
        """
        try:
            redis_client = self._get_redis()
            if redis_client is None:
                self._healthy = False
                return False
                
            result = redis_client.ping()
            self._healthy = True
            return result
        except (ConnectionError, RedisError) as e:
            logger.error(f"Redis ping failed: {str(e)}")
            self._healthy = False
            return False
        
    # key generation with namespace support
    def generate_key(self, prefix: str, *components, namespace: str = None) -> str:
        """
        Generate a standardized cache key with configurable namespace.

        Args:
            prefix (str): Key namespace/prefix
            *components: Key components to be hashed
            namespace (str, optional): Optional higher-level namespace

        Returns:
            str: Generated cache key
        """
        # Convert all components to strings and filter out None values
        str_components = [str(comp) for comp in components if comp is not None]

        # Create a deterministic hash from the components
        component_hash = hashlib.md5(
            ":".join(str_components).encode()
        ).hexdigest()

        # Build the final key with optional namespace
        if namespace:
            return f"{namespace}:{prefix}:{component_hash}"
        else:
            return f"{prefix}:{component_hash}"
    

    def set(self, key: str, value: Any, ttl: Optional[int] = None, 
            data_type: Optional[str] = None) -> bool:
        """
        Set a value in the Redis cache with TTL policy.
        
        Args:
            key (str): Cache key
            value (Any): Value to cache (will be JSON serialized)
            ttl (int, optional): Time-to-live in seconds
            data_type (str, optional): Data type for TTL policy selection
            
        Returns:
            bool: True if successful, False otherwise
        """
        # Select TTL based on data_type or use default
        if ttl is None and data_type is not None:
            ttl = self.TTL_POLICIES.get(data_type, self.DEFAULT_TTL)
        elif ttl is None:
            ttl = self.DEFAULT_TTL
            
        redis_client = self._get_redis()
        if redis_client is None:
            return False
            
        try:
            # Prepare metadata
            metadata = {
                'timestamp': datetime.now().isoformat(),
                'ttl': ttl,
                'data_type': data_type
            }
            
            # Create combined data structure with value and metadata
            cache_data = {
                'data': value,
                'meta': metadata
            }
            
            # JSON serialize the value
            serialized = json.dumps(cache_data)
            
            # Set with expiration
            result = redis_client.setex(key, ttl, serialized)
            return result
        except (ConnectionError, RedisError) as e:
            logger.error(f"Redis set error for key {key}: {str(e)}")
            RedisManager._metrics['errors'] += 1
            RedisManager._metrics['last_error'] = str(e)
            self._healthy = False
            return False
        except Exception as e:
            logger.error(f"Unexpected error in Redis set for key {key}: {str(e)}")
            RedisManager._metrics['errors'] += 1
            return False

    def get(self, key: str, default: Any = None) -> Tuple[Any, bool]:
        """
        Get a value from Redis cache with hit/miss tracking.
        
        Args:
            key (str): Cache key
            default (Any, optional): Default value if key not found
            
        Returns:
            Tuple[Any, bool]: (value, cache_hit)
        """
        RedisManager._metrics['total_requests'] += 1
        
        redis_client = self._get_redis()
        if redis_client is None:
            RedisManager._metrics['misses'] += 1
            return default, False
            
        try:
            serialized = redis_client.get(key)
            if serialized is None:
                RedisManager._metrics['misses'] += 1
                return default, False
                
            # Decode and deserialize the JSON data
            cache_data = json.loads(serialized)
            
            # Extract the actual data from the structure
            value = cache_data.get('data', default)
            
            RedisManager._metrics['hits'] += 1
            return value, True
            
        except (ConnectionError, RedisError) as e:
            logger.error(f"Redis get error for key {key}: {str(e)}")
            RedisManager._metrics['errors'] += 1
            RedisManager._metrics['last_error'] = str(e)
            RedisManager._metrics['misses'] += 1
            self._healthy = False
            return default, False
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error for Redis key {key}: {str(e)}")
            RedisManager._metrics['errors'] += 1
            RedisManager._metrics['misses'] += 1
            return default, False
        except Exception as e:
            logger.error(f"Unexpected error in Redis get for key {key}: {str(e)}")
            RedisManager._metrics['errors'] += 1
            RedisManager._metrics['misses'] += 1
            return default, False

    def invalidate(self, key: str) -> bool:
        """
        Invalidate a specific cache entry.
        
        Args:
            key (str): Cache key to invalidate
            
        Returns:
            bool: True if successful, False otherwise
        """
        redis_client = self._get_redis()
        if redis_client is None:
            return False
            
        try:
            return bool(redis_client.delete(key))
        except (ConnectionError, RedisError) as e:
            logger.error(f"Redis invalidate error for key {key}: {str(e)}")
            self._healthy = False
            return False

    def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate all keys matching a pattern.
        
        Args:
            pattern (str): Redis key pattern with wildcards
            
        Returns:
            int: Number of keys invalidated
        """
        redis_client = self._get_redis()
        if redis_client is None:
            return 0
            
        try:
            keys = [key for key in redis_client.scan_iter(match=pattern)]
            if not keys:
                return 0
                
            return redis_client.delete(*keys)
        except (ConnectionError, RedisError) as e:
            logger.error(f"Redis invalidate_pattern error for {pattern}: {str(e)}")
            self._healthy = False
            return 0

    def get_metrics(self) -> Dict[str, Any]:
        """
        Get cache performance metrics.
        
        Returns:
            Dict[str, Any]: Performance metrics dictionary
        """
        metrics = RedisManager._metrics.copy()
        
        # Calculate hit rate
        total = metrics['hits'] + metrics['misses']
        metrics['hit_rate'] = round((metrics['hits'] / total) * 100, 2) if total > 0 else 0
        
        # Add health status
        metrics['healthy'] = self._healthy
        metrics['connection_pool_active'] = RedisManager._connection_pool is not None
        
        return metrics
        
    def clear_all(self) -> bool:
        """
        Clear the entire cache (use with caution).
        
        Returns:
            bool: True if successful, False otherwise
        """
        redis_client = self._get_redis()
        if redis_client is None:
            return False
            
        try:
            return redis_client.flushdb()
        except (ConnectionError, RedisError) as e:
            logger.error(f"Redis clear_all error: {str(e)}")
            self._healthy = False
            return False