"""
Database migration script for xSwarm application.
Run this script to create or update the database schema.
"""
import json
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
    

def migrate_agents_and_domains():
    """
    Migrate agents and domains from JSON files to the database.
    """
    logger.info("Starting agent and domain data migration...")
    
    try:
        from database.db_config import engine, get_db_session
        from database.models import Agent, Domain
        from sqlalchemy import inspect
        
        # Check if tables exist
        inspector = inspect(engine)
        agents_exists = inspector.has_table('agents')
        domains_exists = inspector.has_table('domains')
        
        if not agents_exists or not domains_exists:
            logger.info("Creating missing tables...")
            from database.db_config import Base
            Base.metadata.create_all(engine)
        
        session = get_db_session()
        try:
            # Migrate agents
            agents_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'agents', 'agents.json')
            if os.path.exists(agents_file):
                with open(agents_file, 'r', encoding='utf-8') as f:
                    agents_data = json.load(f)
                
                for agent_data in agents_data:
                    Agent.create_or_update(session, agent_data)
                
                logger.info(f"Migrated {len(agents_data)} agents to the database")
            else:
                logger.warning("Agents JSON file not found")
            
            # Migrate domains
            domains_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'services', 'domains.json')
            if os.path.exists(domains_file):
                with open(domains_file, 'r', encoding='utf-8') as f:
                    domains_data = json.load(f)
                
                # Process trusted domains
                for domain in domains_data.get('trusted', []):
                    Domain.add_domain(session, domain, 'trusted')
                
                # Process blocked domains
                for domain in domains_data.get('blocked', []):
                    Domain.add_domain(session, domain, 'blocked')
                
                logger.info(f"Migrated domains to the database: {len(domains_data.get('trusted', []))} trusted, {len(domains_data.get('blocked', []))} blocked")
            else:
                # If domains.json doesn't exist, use Config's defaults
                from core import Config
                config = Config()
                
                if hasattr(config, 'SCRAPER_TRUSTED_DOMAINS'):
                    for domain in config.SCRAPER_TRUSTED_DOMAINS:
                        Domain.add_domain(session, domain, 'trusted')
                    logger.info(f"Migrated {len(config.SCRAPER_TRUSTED_DOMAINS)} trusted domains from Config")
                
                if hasattr(config, 'SCRAPER_BLOCKED_DOMAINS'):
                    for domain in config.SCRAPER_BLOCKED_DOMAINS:
                        Domain.add_domain(session, domain, 'blocked')
                    logger.info(f"Migrated {len(config.SCRAPER_BLOCKED_DOMAINS)} blocked domains from Config")
            
            return True
        except Exception as e:
            session.rollback()
            logger.error(f"Error during data migration: {str(e)}")
            raise
        finally:
            session.close()
    
    except Exception as e:
        logger.error(f"Migration failed: {str(e)}")
        return False    
    
# Run migration
def run_migration():
    """
    Run the database migration to create or update tables.
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    logger.info(f"Starting database migration at {timestamp}")
    
    try:
        # Import database configuration and models
        from database.db_config import engine, Base, init_db
        from database.models import Analysis, AnalysisAgent, DomainCache, UserSettings, Agent, Domain
        
        # Run the migration
        logger.info("Creating tables if they don't exist...")
        init_db()
        
        # Verify tables were created
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        logger.info(f"Tables in database: {', '.join(tables)}")
        
        # Migrate agent and domain data
        if 'agents' in tables and 'domains' in tables:
            migrate_agents_and_domains()
        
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