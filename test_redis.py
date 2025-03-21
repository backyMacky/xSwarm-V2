
import os
import sys

# Add the project root to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import the Redis manager
from services.redis_manager import RedisManager

# Initialize Redis with your environment settings
redis = RedisManager.get_instance(
    host=os.getenv('REDIS_HOST', 'localhost'),
    port=int(os.getenv('REDIS_PORT', '6379')),
    db=int(os.getenv('REDIS_DB', '0')),
    password=os.getenv('REDIS_PASSWORD', None)
)

# Test connection
connected = redis.ping()
print(f"Redis connection: {'SUCCESSFUL' if connected else 'FAILED'}")

if connected:
    # Test set and get operations
    test_key = "test:key"
    test_value = {"message": "Redis is working!", "timestamp": "2025-03-13T12:00:00"}
    
    # Set a value
    set_result = redis.set(test_key, test_value, ttl=60)
    print(f"Set test value: {'SUCCESS' if set_result else 'FAILED'}")
    
    # Get the value back
    value, hit = redis.get(test_key)
    print(f"Get test value: {'HIT' if hit else 'MISS'}")
    print(f"Retrieved value: {value}")
    
    # Get metrics
    metrics = redis.get_metrics()
    print("\nRedis Metrics:")
    for key, value in metrics.items():
        print(f"  {key}: {value}")