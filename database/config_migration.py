"""
Configuration Migration Module

This module handles migration of configuration settings from the Config class to the database.
"""

import json
import logging
import os
from datetime import datetime

from sqlalchemy.exc import IntegrityError

# Configure logging
logger = logging.getLogger(__name__)

def migrate_config_to_db():
    """
    Migrates configuration from Config class to the database SystemSetting table.
    """
    from core import Config
    from database.connection import SessionLocal
    from database.models import SystemSetting
    
    # Create a config instance
    config = Config()
    
    # Start a database session
    db = SessionLocal()
    
    try:
        # Attributes to migrate - categorized by group
        config_fields = {
            'ai_config': [
                ('MODEL', str, 'Default model for AI analysis', False),
                ('TEMPERATURE', float, 'Default temperature setting for AI requests', False),
                ('MAX_ROUND', int, 'Maximum number of conversation rounds', False),
                ('MAX_PRO_RUNS', int, 'Maximum number of pro-level runs per day', False),
            ],
            'features': [
                ('WEB_SEARCH_ENABLED', bool, 'Enable web search capability', False),
                ('FINANCIAL_API_ENABLED', bool, 'Enable financial data retrieval', False),
                ('INCLUDE_CITATIONS', bool, 'Include citations in responses', False),
                ('LIBRARIAN_ENABLED', bool, 'Enable librarian agent', False),
                ('KEYWORD_EXTRACTION_METHOD', str, 'Method used for keyword extraction', False),
                ('ENABLE_CHAT_EXTRACTION', bool, 'Enable extraction using chat models', False),
            ],
            'security': [
                ('LOGIN_TIMEOUT', int, 'Session timeout in seconds', False),
                ('SECURITY_HEADERS_ENABLED', bool, 'Enable security headers', False),
            ],
            'apis': [
                ('ASSISTANT_ID', str, 'OpenAI Assistant ID', True),
                ('GOOGLE_API_KEY', str, 'Google API Key', True),
                ('GOOGLE_SEARCH_ENGINE_ID', str, 'Google Search Engine ID', True),
                ('FINANCIAL_API_KEY', str, 'Financial API Key', True),
                ('WORKOS_CLIENT_ID', str, 'WorkOS Client ID', True),
                ('WORKOS_API_KEY', str, 'WorkOS API Key', True),
                ('WORKOS_REDIRECT_URI', str, 'WorkOS Redirect URI', False),
            ],
            'scraper': [
                ('SCRAPER_MIN_CONTENT_LENGTH', int, 'Minimum content length for scraped content', False),
                ('SCRAPER_MAX_SPECIAL_CHAR_RATIO', float, 'Maximum ratio of special characters', False),
                ('SCRAPER_MIN_AVG_WORD_LENGTH', float, 'Minimum average word length', False),
                ('SCRAPER_MAX_AVG_WORD_LENGTH', float, 'Maximum average word length', False),
                ('SCRAPER_EXCERPT_LENGTH', int, 'Maximum excerpt length', False),
                ('SCRAPER_RATE_LIMIT_DELAY', float, 'Rate limiting delay in seconds', False),
                ('SCRAPER_MAX_WORKERS', int, 'Maximum number of worker threads', False),
            ]
        }
        
        # Complex structures that need special handling
        complex_settings = [
            ('VECTOR_STORE_IDS', 'list', 'OpenAI Vector Store IDs', True),
            ('SCRAPER_TRUSTED_DOMAINS', 'set', 'Trusted domains for web scraping', False),
            ('SCRAPER_BLOCKED_DOMAINS', 'set', 'Blocked domains for web scraping', False),
            ('SCRAPER_USER_AGENTS', 'list', 'User agents for web scraping', False),
            ('CONTENT_SECURITY_POLICY', 'dict', 'Content Security Policy settings', False),
            ('FEATURE_POLICY', 'dict', 'Feature Policy settings', False),
        ]
        
        # Count migrated settings
        migrated_count = 0
        
        # Process simple settings
        for group, fields in config_fields.items():
            for field_name, field_type, description, is_sensitive in fields:
                if hasattr(config, field_name):
                    value = getattr(config, field_name)
                    
                    # Convert value to string for storage
                    if value is None:
                        str_value = None
                    elif field_type == bool:
                        str_value = str(value).lower()
                    else:
                        str_value = str(value)
                    
                    setting = SystemSetting(
                        setting_key=field_name,
                        setting_value=str_value,
                        value_type=field_type.__name__,
                        description=description,
                        is_sensitive=is_sensitive,
                        setting_group=group,
                        #setting_metadata={
                        #    'migrated_at': datetime.now().isoformat(),
                        #    'original_type': field_type.__name__
                        #}
                    )
                    
                    try:
                        db.add(setting)
                        db.commit()
                        migrated_count += 1
                        logger.debug(f"Migrated setting: {field_name}")
                    except IntegrityError:
                        db.rollback()
                        logger.warning(f"Setting {field_name} already exists, skipping")
                else:
                    logger.warning(f"Config field {field_name} not found, skipping")
        
        # Process complex settings
        for field_name, field_type, description, is_sensitive in complex_settings:
            if hasattr(config, field_name):
                value = getattr(config, field_name)
                
                # Convert complex types to JSON-compatible format
                if field_type == 'set':
                    json_value = list(value) if value else []
                else:
                    json_value = value
                
                # Serialize to JSON
                str_value = json.dumps(json_value)
                
                setting = SystemSetting(
                    setting_key=field_name,
                    setting_value=str_value,
                    value_type='json',
                    description=description,
                    is_sensitive=is_sensitive,
                    setting_group='complex',
                    #setting_metadata={
                    #    'migrated_at': datetime.now().isoformat(),
                    #    'original_type': field_type
                    #}
                )
                
                try:
                    db.add(setting)
                    db.commit()
                    migrated_count += 1
                    logger.debug(f"Migrated complex setting: {field_name}")
                except IntegrityError:
                    db.rollback()
                    logger.warning(f"Setting {field_name} already exists, skipping")
            else:
                logger.warning(f"Config field {field_name} not found, skipping")
        
        logger.info(f"Config migration completed: {migrated_count} settings migrated")
        return migrated_count
        
    except Exception as e:
        db.rollback()
        logger.error(f"Config migration error: {str(e)}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    migrate_config_to_db()