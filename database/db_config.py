"""
Database configuration for xSwarm application.
Provides connection to PostgreSQL database.
"""
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session
import logging

# Load environment variables
load_dotenv()

# Database connection details
DB_HOST = os.getenv('DB_HOST', '77.160.195.198')
DB_PORT = os.getenv('DB_PORT', '4444')
DB_NAME = os.getenv('DB_NAME', 'xswarm')
DB_USER = os.getenv('DB_USER', 'harun')
DB_PASS = os.getenv('DB_PASS', 'nsungi')

# Create SQLAlchemy database URL
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Create engine
engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)

# Create session factory
SessionFactory = sessionmaker(bind=engine)

# Create scoped session for thread safety
Session = scoped_session(SessionFactory)

# Create base class for declarative models
Base = declarative_base()

logger = logging.getLogger(__name__)

def get_db_session():
    """
    Get a database session with error handling.
    
    Returns:
        SQLAlchemy session object
    """
    session = Session()
    try:
        return session
    except Exception as e:
        logger.error(f"Error creating database session: {str(e)}")
        session.rollback()
        raise e
    
def init_db():
    """
    Initialize database by creating all tables.
    """
    try:
        Base.metadata.create_all(engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        raise e
    
def close_db_connections():
    """
    Close all database connections.
    """
    Session.remove()