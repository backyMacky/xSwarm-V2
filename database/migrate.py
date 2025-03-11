"""
Database migration script for xSwarm application.
Run this script to create or update the database schema.
"""
import os
import sys
import logging
from datetime import datetime

# Add parent directory to the path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def fix_domain_cache_schema():
    """Fix the domain_cache table schema to match the model definition."""
    try:
        from database.db_config import engine
        from sqlalchemy import text
        
        # Check if domain_cache table exists
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        if 'domain_cache' not in tables:
            logger.info("domain_cache table does not exist, nothing to fix")
            return True
            
        # Get existing columns
        existing_columns = {col['name'] for col in inspector.get_columns('domain_cache')}
        logger.info(f"Existing columns in domain_cache table: {existing_columns}")
        
        # Check what columns we need to add
        missing_created_at = 'created_at' not in existing_columns
        missing_updated_at = 'updated_at' not in existing_columns
        
        # Only proceed if we need to make changes
        if not missing_created_at and not missing_updated_at:
            logger.info("Domain cache schema is already correct")
            return True
            
        # Establish connection
        conn = engine.connect()
        trans = conn.begin()
        
        try:
            # Check database dialect to use appropriate SQL
            dialect = engine.dialect.name
            
            # Add missing columns with appropriate SQL for the database
            if dialect == 'postgresql':
                # PostgreSQL syntax
                if missing_created_at:
                    logger.info("Adding created_at column to domain_cache table")
                    conn.execute(text("ALTER TABLE domain_cache ADD COLUMN created_at TIMESTAMP DEFAULT NOW()"))
                    
                if missing_updated_at:
                    logger.info("Adding updated_at column to domain_cache table")
                    conn.execute(text("ALTER TABLE domain_cache ADD COLUMN updated_at TIMESTAMP DEFAULT NOW()"))
            else:
                # SQLite or other database syntax
                if missing_created_at:
                    logger.info("Adding created_at column to domain_cache table")
                    conn.execute(text("ALTER TABLE domain_cache ADD COLUMN created_at TIMESTAMP"))
                    
                if missing_updated_at:
                    logger.info("Adding updated_at column to domain_cache table")
                    conn.execute(text("ALTER TABLE domain_cache ADD COLUMN updated_at TIMESTAMP"))
            
            # Commit transaction
            trans.commit()
            logger.info("Successfully updated domain_cache table schema")
            
            # Verify the changes
            inspector = inspect(engine)
            updated_columns = {col['name'] for col in inspector.get_columns('domain_cache')}
            logger.info(f"Updated columns in domain_cache table: {updated_columns}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating domain_cache table schema: {str(e)}")
            trans.rollback()
            return False
        finally:
            conn.close()
            
    except Exception as e:
        logger.error(f"Error fixing domain_cache schema: {str(e)}")
        return False

def run_migration():
    """
    Run the database migration to create or update tables.
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    logger.info(f"Starting database migration at {timestamp}")
    
    try:
        # Import database configuration and models
        from database.db_config import engine, Base, init_db
        from database.models import Analysis, AnalysisAgent, DomainCache, UserSettings
        
        # Run the migration
        logger.info("Creating tables if they don't exist...")
        init_db()
        
        # Verify tables were created
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        logger.info(f"Tables in database: {', '.join(tables)}")
        
        # Check and fix domain_cache schema if needed
        if 'domain_cache' in tables:
            logger.info("Checking domain_cache schema...")
            schema_fixed = fix_domain_cache_schema()
            if schema_fixed:
                logger.info("Domain cache schema verified/fixed")
            else:
                logger.warning("Failed to fix domain_cache schema")
        
        logger.info("Migration completed successfully")
        
        return True
    except Exception as e:
        logger.error(f"Migration failed: {str(e)}")
        return False