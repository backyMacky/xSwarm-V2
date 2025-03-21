"""
Database Connection Management for xSwarm

This module handles database connection setup and session management.
"""

import os
import logging
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool

# Load environment variables
load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)

# Get database connection parameters from environment
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "xswarm")
DB_USER = os.getenv("DB_USER", "harun")
DB_PASS = os.getenv("DB_PASS", "nsungi")
DB_USE_SSL = os.getenv("DB_USE_SSL", "False").lower() == "true"

# Construct database URL
if DB_HOST.lower() == "localhost" or DB_HOST == "127.0.0.1":
    # Use Unix socket for local connections for better performance
    DB_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
else:
    # For remote connections, consider SSL
    if DB_USE_SSL:
        DB_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}?sslmode=require"
    else:
        DB_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Create SQLAlchemy engine with better pool settings
engine = create_engine(
    DB_URL,
    echo=False,
    poolclass=QueuePool,
    pool_size=10,            # Increase for higher concurrency
    max_overflow=20,         # Allow more overflow connections
    pool_pre_ping=True,      # Verify connections before using
    pool_recycle=3600,       # Recycle connections after an hour
    pool_use_lifo=True,      # Use LIFO for better performance under load
    connect_args={
        "connect_timeout": 10,  # Connection timeout
        "application_name": "xSwarm"  # Identify app in database logs
    }
)

# Create a session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create a base class for declarative models
Base = declarative_base()

def get_db():
    """
    Get a database session.
    
    Usage:
        db = get_db()
        try:
            # Use db session
            ...
        finally:
            db.close()
    """
    db = SessionLocal()
    try:
        return db
    except Exception as e:
        logger.error(f"Database connection error: {str(e)}")
        db.close()
        raise

# Initialization function to create all tables
def init_db():
    """Initialize the database by creating all tables."""
    try:
        # Import models here to avoid circular imports
        # This is fine since init_db is only called explicitly
        from database import models
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        raise

# connection monitoring
def get_pool_status():
    """Get database connection pool status"""
    if not hasattr(engine, 'pool'):
        return {}
        
    return {
        'size': engine.pool.size(),
        'checkedin': engine.pool.checkedin(),
        'overflow': engine.pool.overflow(),
        'checkedout': engine.pool.checkedout(),
    }