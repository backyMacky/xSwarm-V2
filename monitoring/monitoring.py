# In a new file: monitoring.py

from datetime import datetime
import time
from flask import Blueprint, jsonify
from database.connection import get_db, get_pool_status
from sqlalchemy import text
from services.redis_manager import RedisManager
import psutil
import os
import multiprocessing
import logging

logger = logging.getLogger(__name__)
monitoring_bp = Blueprint('monitoring', __name__)

@monitoring_bp.route('/api/health')
def health_check():
    """Comprehensive system health check"""
    health_data = {
        "timestamp": datetime.now().isoformat(),
        "components": {},
        "system": {},
        "status": "healthy"
    }
    
    try:
        # Check database connection
        db_status = check_database()
        health_data["components"]["database"] = db_status
        if db_status["status"] != "healthy":
            health_data["status"] = "degraded"
        
        # Check Redis if available
        redis_status = check_redis()
        health_data["components"]["redis"] = redis_status
        if redis_status["status"] == "unhealthy":
            health_data["status"] = "degraded"
        
        # Check filesystem access
        fs_status = check_filesystem()
        health_data["components"]["filesystem"] = fs_status
        if fs_status["status"] != "healthy":
            health_data["status"] = "degraded"
        
        # Check system resources
        system_status = get_system_stats()
        health_data["system"] = system_status
        if system_status["memory_percent"] > 90 or system_status["cpu_percent"] > 90:
            health_data["status"] = "degraded"
        
        return jsonify(health_data)
    except Exception as e:
        logger.error(f"Health check error: {str(e)}")
        return jsonify({
            "timestamp": datetime.now().isoformat(),
            "status": "unhealthy",
            "error": str(e)
        }), 500

def check_database():
    """Check database connection health"""
    try:
        db = get_db()
        # Simple query to test connection
        result = db.execute(text("SELECT 1")).fetchone()
        db.close()
        
        # Get connection pool stats
        pool_stats = get_pool_status()
        
        return {
            "status": "healthy",
            "message": "Database connection successful",
            "pool": pool_stats
        }
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "message": str(e)
        }

def check_redis():
    """Check Redis connection health"""
    redis = RedisManager.get_instance()
    if not redis:
        return {
            "status": "disabled",
            "message": "Redis is not configured"
        }
    
    try:
        if redis.ping():
            metrics = redis.get_metrics()
            return {
                "status": "healthy",
                "message": "Redis connection successful",
                "metrics": metrics
            }
        else:
            return {
                "status": "unhealthy",
                "message": "Redis ping failed"
            }
    except Exception as e:
        logger.error(f"Redis health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "message": str(e)
        }

def check_filesystem():
    """Check access to critical directories"""
    critical_dirs = ['logs', 'cache', 'user_settings']
    results = {}
    
    for directory in critical_dirs:
        try:
            # Check if directory exists
            if not os.path.exists(directory):
                os.makedirs(directory)
                results[directory] = {
                    "status": "warning",
                    "message": f"Created missing directory: {directory}"
                }
                continue
                
            # Check if directory is writable
            test_file = os.path.join(directory, '.test_write')
            with open(test_file, 'w') as f:
                f.write('test')
            os.remove(test_file)
            
            # Check disk space
            disk_usage = psutil.disk_usage(os.path.abspath(directory))
            free_percent = disk_usage.free / disk_usage.total * 100
            
            if free_percent < 10:
                results[directory] = {
                    "status": "warning",
                    "message": f"Low disk space: {free_percent:.1f}% free",
                    "free_space": disk_usage.free,
                    "total_space": disk_usage.total
                }
            else:
                results[directory] = {
                    "status": "healthy",
                    "message": f"Directory accessible: {directory}",
                    "free_percent": free_percent
                }
                
        except Exception as e:
            results[directory] = {
                "status": "unhealthy",
                "message": f"Error accessing {directory}: {str(e)}"
            }
    
    # Overall filesystem status
    if any(r["status"] == "unhealthy" for r in results.values()):
        return {
            "status": "unhealthy",
            "details": results
        }
    elif any(r["status"] == "warning" for r in results.values()):
        return {
            "status": "degraded",
            "details": results
        }
    else:
        return {
            "status": "healthy",
            "details": results
        }

def get_system_stats():
    """Get system resource statistics"""
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "memory_percent": psutil.virtual_memory().percent,
        "cpu_count": multiprocessing.cpu_count(),
        "load_avg": os.getloadavg() if hasattr(os, 'getloadavg') else None,
        "uptime": int(time.time() - psutil.boot_time())
    }