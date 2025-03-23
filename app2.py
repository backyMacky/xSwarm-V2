from datetime import datetime, timedelta
import os
import sys
import platform
import asyncio
import logging
import signal
import socketio
from aiohttp import web
from hypercorn.asyncio import serve
from hypercorn.config import Config as HyperConfig

from core import Config

# Initialize core components
sio = socketio.AsyncServer(
    async_mode='aiohttp',
    cors_allowed_origins='*',
    logger=True,
    engineio_logger=True
)

app = web.Application()
sio.attach(app)

# Configure logging
log_directory = 'logs'
if not os.path.exists(log_directory):
    os.makedirs(log_directory)

log_file = os.path.join(log_directory, f'app_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

async def initialize_server():
    """Initialize server components and verify environment."""
    try:
        # Log system information
        logger.info(f"Starting server on {platform.system()} {platform.release()}")
        logger.info(f"Python version: {sys.version}")
        
        # Verify required directories
        for directory in ['logs', 'cache', 'user_settings', 'data']:
            if not os.path.exists(directory):
                os.makedirs(directory)
                logger.info(f"Created directory: {directory}")

        # Check configuration
        config = Config()
        required_vars = [
            'OPENAI_API_KEY', 'SECRET_KEY', 'ASSISTANT_ID',
            'VECTOR_STORE_IDS', 'GOOGLE_API_KEY', 'GOOGLE_SEARCH_ENGINE_ID'
        ]
        
        missing_vars = [var for var in required_vars if not getattr(config, var)]
        if missing_vars:
            logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
            return False

        # Start background tasks
        asyncio.create_task(cache_cleanup_task())
        asyncio.create_task(health_check_task())
        
        logger.info("Server initialization completed successfully")
        return True

    except Exception as e:
        logger.error(f"Server initialization failed: {str(e)}")
        return False

async def cache_cleanup_task():
    """Periodic cache cleanup task."""
    while True:
        try:
            from webscraper import WebScraper
            scraper = WebScraper(Config())
            scraper.domain_cache.cleanup()
            logger.info("Cache cleanup completed")
        except Exception as e:
            logger.error(f"Cache cleanup error: {str(e)}")
        await asyncio.sleep(3600)  # Run every hour

async def health_check_task():
    """Periodic health check task."""
    while True:
        try:
            # Monitor system health
            memory_usage = os.popen('free -m').readlines()[1].split()
            cpu_usage = os.popen('top -n1 | grep "Cpu(s)"').readline().strip()
            
            logger.info(f"Health check - Memory: {memory_usage[2]}MB used, CPU: {cpu_usage}")
            
        except Exception as e:
            logger.error(f"Health check error: {str(e)}")
        await asyncio.sleep(300)  # Run every 5 minutes


async def start_server(host='127.0.0.1', port=5000, debug=False):
    """Start the server with WebSocket support."""
    try:
        if not await initialize_server():
            logger.error("Server initialization failed - exiting")
            sys.exit(1)

        # Import routes from the correct location
        try:
            # Method 1: Import the route setup function if it exists
            from backend.routes.core import setup_routes
            setup_routes(app, sio)
            logger.info("Routes set up using backend.routes.core.setup_routes")
        except (ImportError, AttributeError):
            # Method 2: If setup_routes doesn't exist, import all routes
            from backend.routes.core import setup_routes
            logger.info("Routes imported from backend.routes.core")
            
            # Set up SocketIO events if not already defined
            if not hasattr(sio, 'handlers') or 'connect' not in sio.handlers.get('/', {}):
                @sio.event
                async def connect(sid, environ):
                    logger.info(f"Client connected: {sid}")
                    return {'status': 'connected'}
                
                @sio.event
                async def disconnect(sid):
                    logger.info(f"Client disconnected: {sid}")

        # Configure Hypercorn for production behind Nginx
        config = HyperConfig()
        config.bind = f"{host}:{port}"
        config.workers = 4
        config.worker_class = "asyncio"
        config.use_reloader = debug
        config.accesslog = "-"
        config.errorlog = "-"
        config.proxied = True
        config.proxy_headers = True
        
        logger.info(f"Starting server on {host}:{port}")
        await serve(app, config)

    except Exception as e:
        logger.error(f"Server startup failed: {str(e)}")
        sys.exit(1)


async def shutdown(loop, sig=None):
    """Handle graceful shutdown of the application."""
    if sig is not None:
        logger.info(f"Received exit signal {sig.name}")
    
    logger.info("Shutting down server...")
    
    # Cancel all running tasks
    tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    [task.cancel() for task in tasks]
    
    logger.info(f"Cancelling {len(tasks)} outstanding tasks")
    await asyncio.gather(*tasks, return_exceptions=True)
    
    # Close the event loop
    loop.stop()
    logger.info("Shutdown complete.")

def handle_signal(sig, loop):
    """Handle system signals."""
    logger.info(f"Received signal {sig.name}")
    loop.create_task(shutdown(loop, sig))

def run_app():
    """
    Runs the application with automatic restart capability.
    """
    while True:
        try:
            logger.info("Starting application...")
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Register signal handlers
            signals = (signal.SIGTERM, signal.SIGINT)
            for sig in signals:
                loop.add_signal_handler(
                    sig,
                    lambda s=sig: handle_signal(s, loop)
                )
            
            # Start the server
            loop.run_until_complete(start_server(debug=False))
            loop.run_forever()
            
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received...")
            if loop.is_running():
                loop.run_until_complete(shutdown(loop))
            break
            
        except Exception as e:
            logger.error(f"Error occurred: {e}. Restarting in 5 seconds...")
            if loop.is_running():
                loop.run_until_complete(shutdown(loop))
            loop.close()
            asyncio.sleep(5)

if __name__ == "__main__":
    run_app()