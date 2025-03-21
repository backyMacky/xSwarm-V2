"""
Enhanced Database Migration Module for xSwarm

This module handles comprehensive database creation, migrations, and data seeding.
It provides robust mechanisms for:
1. Database initialization
2. Table creation
3. Data migration from JSON/config to database
4. Initial data seeding
5. Validation and error handling
"""

import os
import sys
import json
import logging
from datetime import datetime, timedelta
import re
from typing import List, Dict, Any, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_database():
    """
    Create the PostgreSQL database if it doesn't exist.
    Uses environment variables for configuration.
    """
    try:
        import psycopg2
        from psycopg2 import sql
        from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
        
        # Retrieve database connection parameters
        db_params = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', '5432'),
            'user': os.getenv('DB_USER', 'harun'),
            'password': os.getenv('DB_PASS', 'nsungi'),
            'dbname': 'postgres'  # Connect to default database first
        }
        
        # Establish connection to default database
        conn = psycopg2.connect(**db_params)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        
        cursor = conn.cursor()
        database_name = os.getenv('DB_NAME', 'xswarm')
        
        # Check if database exists
        cursor.execute(
            "SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s", 
            (database_name,)
        )
        exists = cursor.fetchone()
        
        if not exists:
            # Create the database
            cursor.execute(
                sql.SQL("CREATE DATABASE {}").format(
                    sql.Identifier(database_name)
                )
            )
            logger.info(f"Database '{database_name}' created successfully")
        else:
            logger.info(f"Database '{database_name}' already exists")
        
        # Close cursor and connection
        cursor.close()
        conn.close()
        
        return True
    except Exception as e:
        logger.error(f"Error creating database: {str(e)}")
        raise

# LOad agents from JSON file
def load_agents_from_json(filepath: str = 'agents/agents.json') -> List[Dict[str, Any]]:
    """
    Load agents from JSON file with enhanced validation.
    
    Args:
        filepath (str): Path to the agents JSON file
    
    Returns:
        List[Dict[str, Any]]: Validated agent definitions
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            agents = json.load(f)
        
        # Validate agent structure
        validated_agents = []
        for agent in agents:
            try:
                validated_agent = {
                    'name': agent.get('name', '').lower(),
                    'version': str(agent.get('version', '1.0')),
                    'system_message': agent.get('system_message', ''),
                    'metadata': {
                        'description': agent.get('metadata', {}).get('description', ''),
                        'tags': agent.get('metadata', {}).get('tags', []),
                        'capabilities': agent.get('metadata', {}).get('capabilities', []),
                        'tasks': agent.get('metadata', {}).get('tasks', [])
                    },
                    'function_map': agent.get('function_map', {}),
                    'api_config': agent.get('api_config', {}),
                    'is_active': agent.get('is_active', True)
                }
                validated_agents.append(validated_agent)
            except Exception as agent_error:
                logger.warning(f"Skipping invalid agent: {agent_error}")
        
        return validated_agents
    except Exception as e:
        logger.error(f"Error loading agents from {filepath}: {str(e)}")
        return []
    

def clean_domain(domain: str) -> str:
    """
    Clean and normalize domain name.
    
    Args:
        domain (str): Raw domain name or URL
    
    Returns:
        str: Cleaned domain name
    """
    # Remove protocol and path
    domain = domain.lower().replace('https://', '').replace('http://', '')
    domain = domain.split('/')[0]
    
    # Remove 'www.' prefix
    if domain.startswith('www.'):
        domain = domain[4:]
    
    return domain.strip()


def load_domains_from_config(config_obj) -> Dict[str, Dict[str, Any]]:
    """
    Extract domains from configuration.
    
    Args:
        config_obj: Configuration object with domain-related attributes
    
    Returns:
        Dict of domain information
    """
    domains = {}
    
    # Trusted domains
    trusted_domains = getattr(config_obj, 'SCRAPER_TRUSTED_DOMAINS', set())
    for domain in trusted_domains:
        clean_name = clean_domain(domain)
        domains[clean_name] = {
            'domain': clean_name,
            'category': 'trusted',
            'is_trusted': True,
            'is_blocked': False,
            'last_accessed': datetime.now().isoformat(),
            'metadata': {'source': 'config_trusted'}
        }
    
    # Blocked domains
    blocked_domains = getattr(config_obj, 'SCRAPER_BLOCKED_DOMAINS', set())
    for domain in blocked_domains:
        clean_name = clean_domain(domain)
        if clean_name not in domains:
            domains[clean_name] = {
                'domain': clean_name,
                'category': 'blocked',
                'is_trusted': False,
                'is_blocked': True,
                'last_accessed': datetime.now().isoformat(),
                'metadata': {'source': 'config_blocked'}
            }
        else:
            # Update existing domain
            domains[clean_name]['is_blocked'] = True
            domains[clean_name]['category'] = 'blocked'
    
    return domains

# migrate Json to database
def migrate_data(config=None):
    """
    Comprehensive data migration function.
    """
    from database.connection import SessionLocal
    from database.models import Agent, Domain, DomainCategory, SystemSetting
    
    # Create a database session
    db = SessionLocal()
    
    try:
        # Migrate Agents
        logger.info("Starting agent migration...")
        agents_data = load_agents_from_json()
        
        # Track added or updated agents
        migrated_agents = 0
        for agent_data in agents_data:
            # Check for existing agent
            existing_agent = db.query(Agent).filter(
                Agent.name == agent_data['name'], 
                Agent.version == agent_data['version']
            ).first()
            
            if existing_agent:
                # Update existing agent
                for key, value in agent_data.items():
                    if key != 'is_active':
                        setattr(existing_agent, key, value)
                existing_agent.updated_at = datetime.now()
            else:
                # Create new agent
                new_agent = Agent(**agent_data)
                db.add(new_agent)
            
            migrated_agents += 1
        
        logger.info(f"Migrated {migrated_agents} agents")
        
        # Migrate Domains (if config is provided)
        if config:
            logger.info("Starting domain migration...")
            domains_data = load_domains_from_config(config)
            
            # First, ensure categories exist
            categories = {}
            for domain_data in domains_data.values():
                category_name = domain_data.get('category')
                if category_name and category_name not in categories:
                    # Check if category exists in database
                    category = db.query(DomainCategory).filter(
                        DomainCategory.name == category_name
                    ).first()
                    
                    if not category:
                        # Create new category
                        category = DomainCategory(
                            name=category_name,
                            description=f"Domain category for {category_name} domains"
                        )
                        db.add(category)
                        db.flush()  # To get the id
                    
                    categories[category_name] = category.id
            
            migrated_domains = 0
            for domain_data in domains_data.values():
                # Convert category name to category_id
                category_name = domain_data.pop('category', None)
                if category_name and category_name in categories:
                    domain_data['category_id'] = categories[category_name]
                
                # The rest of your domain migration code remains the same
                domain_name = domain_data.get('domain')
                existing_domain = db.query(Domain).filter(
                    Domain.domain_name == domain_name
                ).first()
                
                if existing_domain:
                    # Update existing domain
                    for key, value in domain_data.items():
                        if hasattr(existing_domain, key):
                            setattr(existing_domain, key, value)
                    existing_domain.updated_at = datetime.now()
                else:
                    # Create new domain
                    new_domain = Domain(
                        domain_name=domain_name,
                        category_id=domain_data.get('category_id'),
                        is_trusted=domain_data.get('is_trusted', False),
                        is_blocked=domain_data.get('is_blocked', False),
                        last_accessed=datetime.now()
                    )
                    db.add(new_domain)
                
                migrated_domains += 1
            
            logger.info(f"Migrated {migrated_domains} domains")
        
        # Commit changes
        db.commit()
        
        logger.info("Data migration completed successfully")
        return True
    
    except Exception as e:
        db.rollback()
        logger.error(f"Data migration failed: {str(e)}")
        return False
    finally:
        db.close()


# Initialize system settings
def setup_initial_system_settings(config=None):
    """
    Setup initial system settings from configuration or defaults.
    
    Args:
        config (optional): Configuration object to extract settings
    """
    from database.connection import SessionLocal
    from database.models import SystemSetting
    
    db = SessionLocal()
    
    try:
        # Define default settings
        default_settings = [
            {
                'setting_key': 'MODEL',
                'setting_value': getattr(config, 'MODEL', 'gpt-4o-mini'),
                'value_type': 'string',
                'description': 'Default AI model for analysis',
                'setting_group': 'ai_config'
            },
            {
                'setting_key': 'TEMPERATURE',
                'setting_value': str(getattr(config, 'TEMPERATURE', 0.7)),
                'value_type': 'float',
                'description': 'Default temperature for AI generation',
                'setting_group': 'ai_config'
            },
            {
                'setting_key': 'MAX_ROUND',
                'setting_value': str(getattr(config, 'MAX_ROUND', 7)),
                'value_type': 'int',
                'description': 'Default maximum conversation rounds',
                'setting_group': 'ai_config'
            },
            {
                'setting_key': 'WEB_SEARCH_ENABLED',
                'setting_value': str(getattr(config, 'WEB_SEARCH_ENABLED', True)).lower(),
                'value_type': 'boolean',
                'description': 'Enable web search capability',
                'setting_group': 'features'
            },
            {
                'setting_key': 'FINANCIAL_API_ENABLED',
                'setting_value': str(getattr(config, 'FINANCIAL_API_ENABLED', True)).lower(),
                'value_type': 'boolean',
                'description': 'Enable financial data retrieval',
                'setting_group': 'features'
            }
        ]
        
        migrated_settings = 0
        for setting_data in default_settings:
            # Check for existing setting
            existing_setting = db.query(SystemSetting).filter(
                SystemSetting.setting_key == setting_data['setting_key']
            ).first()
            
            if existing_setting:
                # Update existing setting
                for key, value in setting_data.items():
                    setattr(existing_setting, key, value)
                existing_setting.updated_at = datetime.now()
            else:
                # Create new setting
                new_setting = SystemSetting(**setting_data)
                db.add(new_setting)
            
            migrated_settings += 1
        
        db.commit()
        logger.info(f"Migrated {migrated_settings} system settings")
        return True
    
    except Exception as e:
        db.rollback()
        logger.error(f"System settings migration failed: {str(e)}")
        return False
    finally:
        db.close()


# version tracking with error fixes
@classmethod
def migrate_schema_version(cls, target_version):
    """
    Migrate schema to specified version with transaction support.
    """
    from database.connection import SessionLocal, Base, engine
    from database.models import SystemSetting, SystemSettingMeta
    import logging
    
    # Setup proper logging
    logger = logging.getLogger(__name__)
    
    db = SessionLocal()
    try:
        # Check current version
        current_version = db.query(SystemSetting).filter_by(
            setting_key="schema_version"
        ).first()
        
        current_v = int(current_version.setting_value) if current_version else 0
        target_v = int(target_version)
        
        if current_v >= target_v:
            logger.info(f"Schema already at version {current_v}")
            return True
            
        # Apply migrations based on version difference
        if current_v < 1 and target_v >= 1:
            # Run version 1 migrations
            # Make sure create_tables is defined or imported
            from database.migrations import create_tables
            create_tables()
            
        if current_v < 2 and target_v >= 2:
            # Run version 2 migrations
            # Make sure migrate_agents_from_json is defined or imported
            from database.migrate_data import migrate_agents_from_json
            migrate_agents_from_json()
            
        # Update schema version
        if current_version:
            current_version.setting_value = str(target_v)
        else:
            # Create the SystemSetting without setting_metadata
            new_version_setting = SystemSetting(
                setting_key="schema_version",
                setting_value=str(target_v),
                value_type="int",
                description="Database schema version number",
                setting_group="system",
                is_sensitive=False,
                is_editable=False
            )
            db.add(new_version_setting)
            db.flush()  # Flush to get the ID
            
            # Now add metadata separately
            metadata = SystemSettingMeta(
                system_setting_id=new_version_setting.id,
                meta_key="created_at",
                meta_value=datetime.now().isoformat()
            )
            db.add(metadata)
            
        db.commit()
        logger.info(f"Successfully migrated schema to version {target_v}")
        return True
    except Exception as e:
        db.rollback()
        logger.error(f"Migration error: {str(e)}")
        return False
    finally:
        db.close()
        

def main():
    """
    Main migration entry point.
    """
    try:
        # Import config from the core module
        from core import Config
        config = Config()
        
        # Steps:
        # 1. Create database
        create_database()
        
        # 2. Create tables
        from database.connection import Base, engine
        Base.metadata.create_all(bind=engine)
        
        # 3. Migrate data
        migrate_data(config)
        
        # 4. Setup initial system settings
        setup_initial_system_settings(config)
        
        logger.info("Complete database migration successful")
        return True
    
    except Exception as e:
        logger.error(f"Migration failed: {str(e)}")
        return False

if __name__ == "__main__":
    # Run migration
    success = main()
    sys.exit(0 if success else 1)



