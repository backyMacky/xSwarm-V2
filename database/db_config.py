"""
Database configuration for xSwarm application.
Provides connection to PostgreSQL database with SQLite fallback.
"""
import os
import time
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session
import logging
import importlib.util

# Load environment variables
load_dotenv()

# Set up logging
logger = logging.getLogger(__name__)

# Database connection details with environment variable defaults
DB_HOST = os.getenv('DB_HOST', '77.160.195.198')
DB_PORT = os.getenv('DB_PORT', '4444')
DB_NAME = os.getenv('DB_NAME', 'xswarm')
DB_USER = os.getenv('DB_USER', 'harun')
DB_PASS = os.getenv('DB_PASS', 'nsungi')
DB_FALLBACK_ENABLED = os.getenv('DB_FALLBACK_ENABLED', 'True').lower() in ('true', '1', 't', 'yes')

# Create SQLAlchemy database URL
POSTGRES_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
SQLITE_URL = f"sqlite:///{os.path.join(os.path.dirname(os.path.abspath(__file__)), 'xswarm.db')}"

# Check SQLite availability
SQLITE_AVAILABLE = importlib.util.find_spec('sqlite3') is not None

# Create engine with proper error handling and fallback
def get_engine():
    """
    Get database engine with fallback to SQLite if PostgreSQL connection fails.
    
    Returns:
        SQLAlchemy engine
    """
    # Connection attempt counter
    attempt = 0
    max_attempts = 3
    last_error = None

    # PostgreSQL connection settings
    pg_settings = {
        'echo': False,
        'pool_pre_ping': True,
        'connect_args': {
            'connect_timeout': 60,  # Increased timeout
            'application_name': 'xswarm_app'
        },
        'pool_recycle': 1800,  # Recycle connections after 30 minutes
        'pool_timeout': 30     # Wait up to 30 seconds for a connection from the pool
    }

    # First try PostgreSQL
    while attempt < max_attempts:
        try:
            logger.info(f"Attempting PostgreSQL connection (attempt {attempt + 1}/{max_attempts})")
            engine = create_engine(POSTGRES_URL, **pg_settings)
            
            # Test connection
            with engine.connect() as conn:
                conn.execute("SELECT 1")
                logger.info("PostgreSQL connection successful")
                return engine
                
        except Exception as e:
            last_error = str(e)
            logger.warning(f"PostgreSQL connection attempt {attempt + 1} failed: {last_error}")
            attempt += 1
            
            if attempt < max_attempts:
                # Exponential backoff
                wait_time = 2 ** attempt
                logger.info(f"Waiting {wait_time} seconds before next attempt...")
                time.sleep(wait_time)
    
    # If PostgreSQL connection failed and fallback is enabled, try SQLite
    if DB_FALLBACK_ENABLED and SQLITE_AVAILABLE:
        logger.warning(f"All PostgreSQL connection attempts failed. Last error: {last_error}")
        logger.info("Falling back to SQLite database")
        return create_engine(SQLITE_URL, echo=False)
    else:
        logger.error(f"Database connection failed and no fallback available. Last error: {last_error}")
        # Return a minimal, in-memory SQLite database as last resort
        logger.warning("Using in-memory SQLite database as last resort")
        return create_engine('sqlite:///:memory:', echo=False)

# Create engine
engine = get_engine()

# Create session factory
SessionFactory = sessionmaker(bind=engine)

# Create scoped session for thread safety
Session = scoped_session(SessionFactory)

# Create base class for declarative models
Base = declarative_base()

def get_db_session():
    """
    Get a database session with error handling.
    
    Returns:
        SQLAlchemy session object
    """
    session = Session()
    try:
        # Test session with a simple query
        session.execute("SELECT 1")
        return session
    except Exception as e:
        logger.error(f"Error creating database session: {str(e)}")
        session.rollback()
        raise e
    
def init_db(create_all=True):
    """
    Initialize database by creating all tables.
    
    Args:
        create_all (bool): Whether to create all tables
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        if create_all:
            # Check if tables already exist to avoid errors
            inspector = inspect(engine)
            existing_tables = inspector.get_table_names()
            logger.info(f"Existing tables: {', '.join(existing_tables) if existing_tables else 'None'}")
            
            # Create tables
            Base.metadata.create_all(engine)
            
            # Verify created tables
            inspector = inspect(engine)
            created_tables = inspector.get_table_names()
            new_tables = set(created_tables) - set(existing_tables)
            if new_tables:
                logger.info(f"Created tables: {', '.join(new_tables)}")
            else:
                logger.info("No new tables created")
                
        logger.info("Database initialization completed successfully")
        return True
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        return False
    
def close_db_connections():
    """
    Close all database connections.
    """
    try:
        Session.remove()
        engine.dispose()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error closing database connections: {str(e)}")