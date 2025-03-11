"""
Database initialization script for xSwarm.
This script connects to PostgreSQL and creates the initial database schema.
"""
import os
import sys
import logging
from dotenv import load_dotenv
import psycopg2

# Add parent directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def test_connection():
    """Test connection to PostgreSQL database."""
    # Load environment variables
    load_dotenv()
    
    # Get database connection parameters
    db_host = os.getenv('DB_HOST', '77.160.195.198')
    db_port = os.getenv('DB_PORT', '4444')
    db_name = os.getenv('DB_NAME', 'xswarm')
    db_user = os.getenv('DB_USER', 'harun')
    db_pass = os.getenv('DB_PASS', 'nsungi')
    
    logger.info(f"Testing connection to PostgreSQL database at {db_host}:{db_port}/{db_name}")
    
    try:
        # Connect to database
        conn = psycopg2.connect(
            host=db_host,
            port=db_port,
            dbname=db_name,
            user=db_user,
            password=db_pass
        )
        
        # Create a cursor
        cur = conn.cursor()
        
        # Test the connection
        cur.execute("SELECT version();")
        version = cur.fetchone()
        logger.info(f"Connected to PostgreSQL: {version[0]}")
        
        # Close cursor and connection
        cur.close()
        conn.close()
        
        return True
    except Exception as e:
        logger.error(f"Error connecting to PostgreSQL: {str(e)}")
        return False

def create_database():
    """Run database migration to create tables."""
    try:
        from database.migrate import run_migration
        
        success = run_migration()
        if success:
            logger.info("Database tables created successfully")
            return True
        else:
            logger.error("Failed to create database tables")
            return False
    except Exception as e:
        logger.error(f"Error creating database: {str(e)}")
        return False

if __name__ == "__main__":
    logger.info("Starting database initialization")
    
    # Test connection
    if test_connection():
        logger.info("Database connection test passed")
        
        # Create database tables
        if create_database():
            logger.info("Database initialization completed successfully")
            sys.exit(0)
        else:
            logger.error("Database initialization failed")
            sys.exit(1)
    else:
        logger.error("Database connection test failed")
        sys.exit(1)