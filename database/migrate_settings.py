"""
Migration script to create the system_settings table and migrate existing configuration values.
"""
import os
import sys
import json
import logging
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import inspect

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

def migrate_system_settings():
    """
    Migrate system settings by:
    1. Creating the system_settings table if it doesn't exist
    2. Migrating existing configuration values from the Config class and .env file
    """
    try:
        from database.db_config import engine, Base, get_db_session
        from database.models import SystemSettings
        from core import Config
        
        # Create the system_settings table if it doesn't exist
        # Using the proper inspect pattern as per the error message
        inspector = inspect(engine)
        if not inspector.has_table('system_settings'):
            logger.info("Creating system_settings table...")
            Base.metadata.tables['system_settings'].create(engine)
            logger.info("system_settings table created successfully")
        else:
            logger.info("system_settings table already exists")
        
        # Get database session
        session = get_db_session()
        
        try:
            # Create a Config instance to access default values
            config = Config()
            
            # Load .env file
            load_dotenv()
            
            # Define core configuration keys to migrate
            config_keys = {
                # Core settings
                'MODEL': {'value': config.MODEL, 'category': 'openai', 'description': 'OpenAI model name'},
                'TEMPERATURE': {'value': config.TEMPERATURE, 'category': 'openai', 'description': 'Temperature for OpenAI API'},
                'MAX_ROUND': {'value': config.MAX_ROUND, 'category': 'conversation', 'description': 'Maximum conversation rounds'},
                'MAX_PRO_RUNS': {'value': config.MAX_PRO_RUNS, 'category': 'runtime', 'description': 'Maximum professional runs'},
                'MAX_ARTICLES': {'value': config.MAX_ARTICLES, 'category': 'content', 'description': 'Maximum articles to retrieve'},
                'SUMMARY_CHAR_LIMIT': {'value': config.SUMMARY_CHAR_LIMIT, 'category': 'content', 'description': 'Character limit for summaries'},
                'MODE': {'value': config.MODE, 'category': 'application', 'description': 'Application mode'},
                'WEB_SEARCH_ENABLED': {'value': config.WEB_SEARCH_ENABLED, 'category': 'features', 'description': 'Enable web search'},
                'FINANCIAL_API_ENABLED': {'value': config.FINANCIAL_API_ENABLED, 'category': 'features', 'description': 'Enable financial API'},
                'INCLUDE_CITATIONS': {'value': config.INCLUDE_CITATIONS, 'category': 'content', 'description': 'Include citations in output'},
                'LIBRARIAN_ENABLED': {'value': config.LIBRARIAN_ENABLED, 'category': 'features', 'description': 'Enable librarian agent'},
                'FORCE_DEFAULTS': {'value': config.FORCE_DEFAULTS, 'category': 'application', 'description': 'Force default settings'},
                'KEYWORD_EXTRACTION_METHOD': {'value': config.KEYWORD_EXTRACTION_METHOD, 'category': 'nlp', 'description': 'Method for keyword extraction'},
                'ENABLE_CHAT_EXTRACTION': {'value': config.ENABLE_CHAT_EXTRACTION, 'category': 'features', 'description': 'Enable chat extraction'},
                'MAX_TOKENS': {'value': config.MAX_TOKENS, 'category': 'openai', 'description': 'Maximum tokens for API requests'},
                
                # API Keys and sensitive values (use environment variables)
                'OPENAI_API_KEY': {'value': os.getenv('OPENAI_API_KEY', ''), 'category': 'api_keys', 'description': 'OpenAI API key'},
                'SECRET_KEY': {'value': os.getenv('SECRET_KEY', ''), 'category': 'security', 'description': 'Application secret key'},
                'ASSISTANT_ID': {'value': os.getenv('ASSISTANT_ID', ''), 'category': 'openai', 'description': 'OpenAI Assistant ID'},
                'GOOGLE_API_KEY': {'value': os.getenv('GOOGLE_API_KEY', ''), 'category': 'api_keys', 'description': 'Google API key'},
                'GOOGLE_SEARCH_ENGINE_ID': {'value': os.getenv('GOOGLE_SEARCH_ENGINE_ID', ''), 'category': 'api_keys', 'description': 'Google Search Engine ID'},
                'FINANCIAL_API_KEY': {'value': os.getenv('FINANCIAL_API_KEY', ''), 'category': 'api_keys', 'description': 'Financial API key'},
                
                # Database settings
                'DB_HOST': {'value': os.getenv('DB_HOST', '77.160.195.198'), 'category': 'database', 'description': 'Database host'},
                'DB_PORT': {'value': os.getenv('DB_PORT', '4444'), 'category': 'database', 'description': 'Database port'},
                'DB_NAME': {'value': os.getenv('DB_NAME', 'xswarm'), 'category': 'database', 'description': 'Database name'},
                'DB_USER': {'value': os.getenv('DB_USER', 'harun'), 'category': 'database', 'description': 'Database user'},
            }
            
            # Migrate settings
            migrated_count = 0
            
            for key, config_data in config_keys.items():
                value = config_data['value']
                
                # Skip empty values
                if value is None or (isinstance(value, str) and value.strip() == ''):
                    continue
                    
                # Set metadata based on source
                meta_data = {
                    'source': 'env_var' if key in os.environ else 'config_default',
                    'migrated_at': datetime.now().isoformat(),
                    'is_sensitive': key in ['OPENAI_API_KEY', 'SECRET_KEY', 'DB_USER', 'DB_PASS']
                }
                
                # Handle non-JSON serializable types
                if isinstance(value, (set, tuple)):
                    value = list(value)
                
                # Add to database
                SystemSettings.set_value(
                    session,
                    key=key, 
                    value=value,
                    description=config_data.get('description'),
                    category=config_data.get('category'),
                    settings_metadata=meta_data  # Using settings_metadata instead of metadata
                )
                
                migrated_count += 1
                logger.info(f"Migrated setting: {key}")
            
            # Migrate scraper settings
            if hasattr(config, 'SCRAPER_TRUSTED_DOMAINS'):
                SystemSettings.set_value(
                    session,
                    key='SCRAPER_TRUSTED_DOMAINS',
                    value=list(config.SCRAPER_TRUSTED_DOMAINS),
                    description='Trusted domains for web scraper',
                    category='scraper',
                    settings_metadata={'source': 'config_default', 'migrated_at': datetime.now().isoformat()}
                )
                migrated_count += 1
                
            if hasattr(config, 'SCRAPER_BLOCKED_DOMAINS'):
                SystemSettings.set_value(
                    session,
                    key='SCRAPER_BLOCKED_DOMAINS',
                    value=list(config.SCRAPER_BLOCKED_DOMAINS),
                    description='Blocked domains for web scraper',
                    category='scraper',
                    settings_metadata={'source': 'config_default', 'migrated_at': datetime.now().isoformat()}
                )
                migrated_count += 1
                
            # Collect and migrate any user settings files
            user_settings_dir = 'user_settings'
            if os.path.exists(user_settings_dir):
                for filename in os.listdir(user_settings_dir):
                    if filename.endswith('.json'):
                        try:
                            filepath = os.path.join(user_settings_dir, filename)
                            with open(filepath, 'r', encoding='utf-8') as f:
                                user_settings = json.load(f)
                                
                            # Extract client IP from filename
                            client_ip = filename.split('-')[-1].split('.')[0]
                            
                            # Store user settings
                            SystemSettings.set_value(
                                session,
                                key=f'USER_SETTINGS_{client_ip}',
                                value=user_settings.get('settings', {}),
                                description=f'User settings for {client_ip}',
                                category='user_settings',
                                settings_metadata={
                                    'source': 'user_settings_file',
                                    'client_ip': client_ip,
                                    'timestamp': user_settings.get('timestamp'),
                                    'migrated_at': datetime.now().isoformat()
                                }
                            )
                            migrated_count += 1
                            logger.info(f"Migrated user settings for {client_ip}")
                        except Exception as e:
                            logger.error(f"Error migrating user settings file {filename}: {str(e)}")
            
            logger.info(f"Successfully migrated {migrated_count} settings to the database")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error during settings migration: {str(e)}")
            raise
        finally:
            session.close()
        
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {str(e)}")
        return False

if __name__ == "__main__":
    logger.info("Starting system settings migration...")
    success = migrate_system_settings()
    if success:
        logger.info("System settings migration completed successfully")
        sys.exit(0)
    else:
        logger.error("System settings migration failed")
        sys.exit(1)