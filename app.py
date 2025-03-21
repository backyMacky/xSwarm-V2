# import ssl
#if not hasattr(ssl, 'wrap_socket'):
#    #ssl.wrap_socket = ssl.SSLSocket
#import eventlet.green.thread as green_thread
#if not hasattr(green_thread, 'daemon_threads_allowed'):
#    green_thread.daemon_threads_allowed = True  # or set it to a suitable default value
#import eventlet
#eventlet.monkey_patch()


from gevent import monkey
monkey.patch_all()  # Critical for gevent compatibility

# Ensure path is set up for imports
import os
import sys
import logging

# Configure proper logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create Config instance first, before any other imports
from core import Config
config = Config()  # Create the global config instance

# Now import the rest
from core import *

# Check if database module exists and its status
try:
    logger.info("Attempting to load database module...")
    from database.connection import Base, engine
    logger.info("Database module loaded successfully")
except ImportError as e:
    logger.error(f"Database module not found: {str(e)}")
except Exception as e:
    logger.error(f"Error loading database module: {str(e)}")
    logger.error(traceback.format_exc())

# Explicitly initialize database after config is available
try:
    logger.info("Starting database table initialization...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized successfully")
except Exception as e:
    error_traceback = traceback.format_exc()
    logger.error(f"Database initialization error: {str(e)}")
    print(f"DETAILED ERROR TRACEBACK:\n{error_traceback}")

# -----------------------------------
# Web Scraping and Keyword Analysis
# -----------------------------------

def _extract_lists_from_text(text: str) -> tuple[str, list]:
    """
    Helper function to extract lists from text while preserving non-list content.
    Returns the non-list text and a list of list items with their indentation levels.
    """
    list_items = []
    non_list_parts = []
    current_text = ''
    
    # Split text into segments based on bullet points
    segments = text.replace('\n- ', '||||- ').replace('- ', '||||- ').split('||||')
    
    for segment in segments:
        if segment.startswith('- '):
            # Process any accumulated non-list text
            if current_text.strip():
                non_list_parts.append(current_text.strip())
                current_text = ''
                
            # Count leading spaces for indentation
            indent = len(segment) - len(segment.lstrip())
            content = segment[2:].strip()  # Remove "- " and whitespace
            list_items.append((indent, content))
        else:
            current_text += segment
            
    # Add any remaining non-list text
    if current_text.strip():
        non_list_parts.append(current_text.strip())
        
    return ' '.join(non_list_parts), list_items


# Redis initialization
def initialize_redis():
    """Initialize Redis connection and integrate with config"""
    try:
        from services.redis_manager import RedisManager
        
        # Get Redis connection parameters from environment variables
        redis_host = os.getenv('REDIS_HOST', 'localhost')
        redis_port = int(os.getenv('REDIS_PORT', '6379'))
        redis_db = int(os.getenv('REDIS_DB', '0'))
        redis_password = os.getenv('REDIS_PASSWORD', None)
        redis_use_ssl = os.getenv('REDIS_USE_SSL', 'False').lower() == 'true'
        redis_max_connections = int(os.getenv('REDIS_MAX_CONNECTIONS', '10'))
        redis_socket_timeout = int(os.getenv('REDIS_SOCKET_TIMEOUT', '3'))
        
        # Initialize Redis manager with connection pooling
        redis = RedisManager.get_instance(
            host=redis_host,
            port=redis_port,
            db=redis_db,
            password=redis_password,
            ssl=redis_use_ssl,
            socket_timeout=redis_socket_timeout,
            socket_keepalive=True,
            retry_on_timeout=True,
            max_connections=redis_max_connections
        )
        
        # Test connection
        if redis.ping():
            logger.info(f"Redis connected successfully at {redis_host}:{redis_port}")
            
            # Attach to config for global access
            config.redis = redis
            config.initialize_redis = lambda: True  # Placeholder to avoid re-initialization
            
            # Print cache statistics if any exist
            metrics = redis.get_metrics()
            if metrics.get('total_requests', 0) > 0:
                hit_rate = metrics.get('hit_rate', 0)
                logger.info(f"Redis cache statistics: {hit_rate:.1f}% hit rate from {metrics.get('total_requests', 0)} requests")
            
            return True
        else:
            logger.warning(f"Redis connection test failed at {redis_host}:{redis_port}")
            return False
            
    except ImportError:
        logger.warning("Redis manager not available. Install Redis dependencies to enable caching.")
        return False
    except Exception as e:
        logger.error(f"Redis initialization error: {str(e)}")
        return False
     

from services.webscraper import WebScraper

from services.keyword_analyzer import KeywordAnalyzer

from agents.agent_functions import AgentFunctionHandler

from services.financial_data_retriever import FinancialDataRetriever
       
        
# -----------------------------------
# OpenAI Assistant Integration
# -----------------------------------

from services.openai import OpenAIAssistant
       
# -----------------------------------
# Librarian Agent
# -----------------------------------

from agents.librarian_agent import LibrarianAgent

from services.domain_cache import DomainCache

# -----------------------------------
# Agent Factory
# -----------------------------------

from agents.agent_factory import *

# -----------------------------------
# Business Analyzer
# -----------------------------------

from services.utils.progressmonitor import *
#from services.business_analyzer import BusinessAnalyzer

# -----------------------------------
# Flask Application Setup
# -----------------------------------

from backend.app import *

# -----------------------------------
# HTML Template
# -----------------------------------

from templates.tools.html_template import HTML_TEMPLATE
from templates.tools.agent_management_template import AGENT_MANAGEMENT_TEMPLATE

# -----------------------------------
# Flask Routes
# -----------------------------------

def get_selected_agents(selected_agents_raw):
    """Update function to use new validation"""
    selected_agents = []
    for agent_str in selected_agents_raw:
        parts = agent_str.split('|')
        if len(parts) != 2:
            logger.warning(f"Invalid agent format: {agent_str}")
            continue
            
        agent = AgentFactory.get_agent(parts[0], parts[1])
        if agent:
            selected_agents.append({
                'name': parts[0],
                'version': parts[1]
            })
            
    return selected_agents

def validate_form_data(project_brief, selected_agents, temperature, max_round):
    """
    Validates the form data and returns a list of error messages if any validation fails.
    """
    errors = []
    if not project_brief:
        errors.append("Project brief cannot be empty.")
    if not selected_agents:
        errors.append("Please select at least one agent to run.")
    if not (0 <= temperature <= 1):
        errors.append("Temperature must be between 0 and 1.")
    if max_round <= 0:
        errors.append("Max rounds must be a positive integer.")
    return errors

# Add this new class to your Python code, before the Flask routes

#import backend.socketio.socketio
import backend.routes.core

# -----------------------------------
# Entry Point
# -----------------------------------

if __name__ == "__main__":
    # Ensure that the necessary environment variables are set
    missing_vars = []
    required_vars = [
        'OPENAI_API_KEY', 
        'SECRET_KEY', 
        'ASSISTANT_ID', 
        'VECTOR_STORE_IDS', 
        'GOOGLE_API_KEY', 
        'GOOGLE_SEARCH_ENGINE_ID'
    ]
    
    for var in required_vars:
        if not getattr(config, var):
            missing_vars.append(var)
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        sys.exit(1)
    
    # Gevent configuration
    from gevent import monkey
    monkey.patch_all()
    
    try:
        # Additional startup checks
        logger.info("Starting xSwarm application")
        logger.info(f"Running on host: 0.0.0.0, port: 5000")
        
        # Optional: Initialize critical services
        try:
            # Initialize Redis if configured
            if hasattr(config, 'initialize_redis'):
                config.initialize_redis()
        except Exception as redis_error:
            logger.warning(f"Redis initialization failed: {redis_error}")
        
        # Configure server
        server_options = {
            'host': '0.0.0.0',
            'port': 5000,
            'debug': False,
            'use_reloader': False
        }
        
        # Startup logging
        logger.info("Performing pre-startup checks...")
        
        # Run the Flask-SocketIO server
        socketio.run(
            app, 
            **server_options
        )
    
    except Exception as startup_error:
        # Comprehensive error logging
        logger.error(f"Critical startup error: {startup_error}")
        logger.error(f"Startup trace: {traceback.format_exc()}")
        sys.exit(1)