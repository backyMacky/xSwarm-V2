# Apply Eventlet monkey patching as the very first import (if needed)
# import eventlet
# eventlet.monkey_patch()

# -----------------------------
# Core Flask and Extensions
# -----------------------------
from flask import (
    Flask, request, render_template_string, flash, jsonify, send_file, session,
    redirect, url_for, render_template, make_response, send_from_directory
)
from flask_socketio import SocketIO, emit
from flask_talisman import Talisman
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# -----------------------------
# Standard Libraries
# -----------------------------
import os
import random
import string
import sys
import logging
import time
import json
import hashlib
import re
from functools import wraps
from urllib.parse import urlparse, urljoin
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple, Union
from markupsafe import Markup
import threading

# -----------------------------
# Web Scraping and Networking
# -----------------------------
import requests
from bs4 import BeautifulSoup

# -----------------------------
# OpenAI SDK
# -----------------------------
from openai import OpenAI

# -----------------------------
# Text Processing and Sanitization
# -----------------------------
import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from collections import Counter, defaultdict
import yake
import bleach
from bleach.css_sanitizer import CSSSanitizer
import tinycss2

# -----------------------------
# Markdown Rendering
# -----------------------------
import markdown

# -----------------------------
# Debugging and Traceback Handling
# -----------------------------
import traceback

# -----------------------------
# Domain Monitoring and Templating
# -----------------------------
from typing_extensions import override
from templates.tools.domain_monitoring import DOMAIN_MONITORING_TEMPLATE

# -----------------------------
# Optional Autogen Import
# -----------------------------
import autogen

# -----------------------------
# Ensure Required Directories Exist
# -----------------------------
LOGS_DIR = 'logs'
if not os.path.exists(LOGS_DIR):
    os.makedirs(LOGS_DIR)

# -----------------------------
# Utility Functions
# -----------------------------
def generate_log_filename():
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    random_str = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
    filename = f"log_{timestamp}_{random_str}.txt"
    return os.path.join(LOGS_DIR, filename)

def generate_random_string(length=16):
    characters = string.ascii_letters + string.digits
    return ''.join(random.choices(characters, k=length))

# -----------------------------
# Configuration Settings
# -----------------------------
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()
logger = logging.getLogger(__name__)

class SettingsService:
    """
    Service for managing settings in the database.
    This separates database logic from the Config class.
    """
    
    @staticmethod
    def get_setting(key: str, default=None) -> Any:
        """
        Get a setting value from the database.
        
        Args:
            key: Setting key
            default: Default value if not found
            
        Returns:
            Setting value or default
        """
        try:
            from database.db_config import get_db_session
            from database.models import SystemSettings
            
            session = get_db_session()
            try:
                return SystemSettings.get_value(session, key, default)
            finally:
                session.close()
                
        except ImportError:
            logger.warning("Database modules not available, using default")
            return default
        except Exception as e:
            logger.error(f"Error getting setting {key}: {str(e)}")
            return default
    
    @staticmethod
    def set_setting(key: str, value: Any, description: str = None, category: str = None, metadata: Dict = None) -> bool:
        """
        Set a setting value in the database.
        
        Args:
            key: Setting key
            value: Value to set
            description: Optional setting description
            category: Optional setting category
            metadata: Optional metadata dictionary
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            from database.db_config import get_db_session
            from database.models import SystemSettings
            
            session = get_db_session()
            try:
                SystemSettings.set_value(
                    session, 
                    key=key,
                    value=value,
                    description=description,
                    category=category,
                    metadata=metadata
                )
                return True
            finally:
                session.close()
                
        except ImportError:
            logger.warning("Database modules not available, setting not saved")
            return False
        except Exception as e:
            logger.error(f"Error setting {key}: {str(e)}")
            return False
    
    @staticmethod
    def get_setting_history(key: str) -> List[Dict]:
        """
        Get the history of a setting.
        
        Args:
            key: Setting key
            
        Returns:
            List[Dict]: List of historical values
        """
        try:
            from database.db_config import get_db_session
            from database.models import SystemSettings
            
            session = get_db_session()
            try:
                settings = SystemSettings.get_history(session, key)
                
                history = []
                for setting in settings:
                    history.append({
                        'value': setting.value,
                        'version': setting.version,
                        'is_active': setting.is_active,
                        'created_at': setting.created_at.isoformat() if setting.created_at else None,
                        'updated_at': setting.updated_at.isoformat() if setting.updated_at else None,
                        'metadata': setting.metadata
                    })
                    
                return history
            finally:
                session.close()
                
        except ImportError:
            logger.warning("Database modules not available, history not available")
            return []
        except Exception as e:
            logger.error(f"Error getting setting history for {key}: {str(e)}")
            return []
    
    @staticmethod
    def get_client_settings(client_ip: str, default_settings: Dict) -> Dict:
        """
        Get settings for specific client IP.
        
        Args:
            client_ip: Client IP address
            default_settings: Default settings to use if no client settings found
            
        Returns:
            Dict: Client settings
        """
        try:
            from database.db_config import get_db_session
            from database.models import SystemSettings
            
            session = get_db_session()
            try:
                # Look for specific client settings
                key = f"USER_SETTINGS_{client_ip}"
                settings = SystemSettings.get_value(session, key)
                
                return settings if settings else default_settings
            finally:
                session.close()
                
        except ImportError:
            logger.warning("Database modules not available")
            return default_settings
        except Exception as e:
            logger.error(f"Error getting client settings for {client_ip}: {str(e)}")
            return default_settings
    
    @staticmethod
    def save_client_settings(client_ip: str, settings: Dict) -> bool:
        """
        Save settings for specific client IP.
        
        Args:
            client_ip: Client IP address
            settings: Settings to save
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            from database.db_config import get_db_session
            from database.models import SystemSettings
            
            session = get_db_session()
            try:
                # Store in database with metadata
                key = f"USER_SETTINGS_{client_ip}"
                SystemSettings.set_value(
                    session,
                    key=key,
                    value=settings,
                    description=f"User settings for {client_ip}",
                    category="user_settings",
                    metadata={
                        'client_ip': client_ip,
                        'updated_at': datetime.now().isoformat()
                    }
                )
                
                logger.info(f"Saved settings to database for client {client_ip}")
                return True
            except Exception as db_error:
                session.rollback()
                logger.error(f"Error saving settings to database: {str(db_error)}")
                return False
            finally:
                session.close()
        except ImportError:
            logger.warning("Database modules not available")
            return False
        except Exception as e:
            logger.error(f"Error saving client settings for {client_ip}: {str(e)}")
            return False

@dataclass
class Config:
    """Configuration settings with database and environment variable support via SettingsService"""
    PROJECT_ROOT: str = field(default_factory=lambda: os.path.abspath(os.path.dirname(os.path.dirname(__file__))))
    
    # Default configuration values (fallback if not in database or env)
    OPENAI_API_KEY: str = field(default_factory=lambda: os.getenv('OPENAI_API_KEY', 'your-openAI-key'))
    MODEL: str = "gpt-4o-mini"
    TEMPERATURE: float = 0.8
    MAX_ROUND: int = 7
    MAX_PRO_RUNS: int = 3
    MAX_ARTICLES: int = 20
    SUMMARY_CHAR_LIMIT: int = 1250
    ADMIN_PASSWORD: str = field(default_factory=lambda: os.getenv('ADMIN_PASSWORD', "Your password here"))
    LOGIN_TIMEOUT: int = 3600  # Session timeout in seconds (1 hour)
    MODE: str = "project"
    WEB_SEARCH_ENABLED: bool = True
    FINANCIAL_API_KEY: str = field(default_factory=lambda: os.getenv('FINANCIAL_API_KEY', ''))
    FINANCIAL_API_ENABLED: bool = True
    INCLUDE_CITATIONS: bool = False
    LIBRARIAN_ENABLED: bool = True
    FORCE_DEFAULTS: bool = False
    KEYWORD_EXTRACTION_METHOD: str = "combined"
    ENABLE_CHAT_EXTRACTION: bool = True
    SECRET_KEY: str = field(default_factory=lambda: os.getenv('SECRET_KEY', 'your-secret-key'))
    ASSISTANT_ID: str = field(default_factory=lambda: os.getenv('ASSISTANT_ID', 'your-secret-key'))
    VECTOR_STORE_IDS: List[str] = field(default_factory=lambda: os.getenv('VECTOR_STORE_IDS', 'your-secret-key').split(','))
    GOOGLE_API_KEY: str = field(default_factory=lambda: os.getenv('GOOGLE_API_KEY', 'your-secret-key'))
    GOOGLE_SEARCH_ENGINE_ID: str = field(default_factory=lambda: os.getenv('GOOGLE_SEARCH_ENGINE_ID', 'your-secret-key'))
    MAX_TOKENS: int = 400  # Default value for max tokens
    
    # Business patterns and other complex defaults
    SCRAPER_TRUSTED_DOMAINS: set = field(default_factory=lambda: {
        'wikipedia.org', 'forbes.com', 'mckinsey.com', 'wsj.com',
        'ft.com', 'reuters.com', 'bloomberg.com', 'hbr.org',
        'techcrunch.com', 'inc.com', 'statista.com', 'gartner.com',
        'worldbank.org', 'un.org', 'imf.org', 'who.int', 'weforum.org'
    })
    SCRAPER_BLOCKED_DOMAINS: set = field(default_factory=lambda: {
        'docker.com', 'blockedsite.org', 'ignore-this-domain.net',
        'facebook.com', 'instagram.com', 'twitter.com', 'linkedin.com',
        'tiktok.com', 'amazon.com', 'ebay.com', 'aliexpress.com',
        'elsevier.com', 'jstor.org', 'ticketmaster.com', 'eventbrite.com',
        'paypal.com', 'stripe.com', 'gov', 'edu', 'apple.com',
        'cloud.google.com', 'stackoverflow.com', 'github.com',
        'microsoft.com', 'oracle.com', 'salesforce.com', 'sap.com',
        'ibm.com', 'adobe.com', 'aws.amazon.com', 'zoom.us', 
        'slack.com', 'dropbox.com', 'box.com', 'notion.so',
        'atlassian.com', 'asana.com', 'trello.com', 'okta.com',
        'zendesk.com', 'shopify.com', 'pinterest.com', 'quora.com',
        'reddit.com', 'craigslist.org', 'netflix.com', 'hulu.com',
        'disneyplus.com', 'spotify.com', 'uber.com', 'lyft.com',
        'airbnb.com', 'booking.com', 'expedia.com', 'reddit.com', 
        'youtube.com', 'schipol.nl'
    })
    SCRAPER_USER_AGENTS: list = field(default_factory=lambda: [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/605.1.15',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0'
    ])
    
    # Additional settings with defaults
    SCRAPER_MIN_CONTENT_LENGTH: int = 500
    SCRAPER_MAX_SPECIAL_CHAR_RATIO: float = 0.3
    SCRAPER_MIN_AVG_WORD_LENGTH: float = 2.0
    SCRAPER_MAX_AVG_WORD_LENGTH: float = 15.0
    SCRAPER_EXCERPT_LENGTH: int = 2500
    SCRAPER_RATE_LIMIT_DELAY: int = 0.5
    SCRAPER_MAX_WORKERS: int = 5
    
    # WorkOS settings
    WORKOS_CLIENT_ID: str = field(default_factory=lambda: os.getenv('WORKOS_CLIENT_ID', "client_01JCK9X6Q9P4TRMB7RR5V41NGS"))
    WORKOS_API_KEY: str = field(default_factory=lambda: os.getenv('WORKOS_API_KEY', "sk_test_a2V5XzAxSkNLOVg2MFZKUllFQUVERkc1MkQ1R0gxLHRzNjlLdjNJaXd3ZTlrWTZHa3Q0cHpYNG0"))
    WORKOS_REDIRECT_URI: str = "http://localhost:3000/callback"
    WORKOS_COOKIE_PASSWORD: str = field(default_factory=lambda: os.getenv('WORKOS_COOKIE_PASSWORD', "Kokotko123+"))
    
    # Security settings with defaults
    SECURITY_HEADERS_ENABLED: bool = False
    CONTENT_SECURITY_POLICY: Dict = field(default_factory=lambda: {
        'default-src': "'self'",
        'script-src': ["'self'", "'unsafe-inline'", 'cdnjs.cloudflare.com'],
        'style-src': ["'self'", "'unsafe-inline'", 'cdnjs.cloudflare.com', 'fonts.googleapis.com'],
        'img-src': "'self' data: https:",
        'font-src': ["'self'", 'cdnjs.cloudflare.com', 'fonts.gstatic.com', 'fonts.googleapis.com'],
        'connect-src': "'self'"
    })
    FEATURE_POLICY: Dict = field(default_factory=lambda: {
        'geolocation': "'none'",
        'camera': "'none'",
        'microphone': "'none'"
    })
    VECTOR_DB_CONFIG: Dict[str, Dict[str, Any]] = field(default_factory=lambda: {
        db_type: json.loads(config) if isinstance(config, str) else config
        for db_type, config in {
            'weaviate': os.getenv('WEAVIATE_CONFIG', '{}'),
            'airweave': os.getenv('AIRWEAVE_CONFIG', '{}'),
        }.items()
        if config and config != '{}'
    })
    

    def __post_init__(self):
        """Initialize additional attributes after dataclass initialization"""
        self.settings_cache = {}  # Store settings per IP
        self.settings_ttl = timedelta(hours=160)  # Settings validity period
        self._db_cache = {}  # Cache for database settings
        self._cache_lock = threading.Lock()  # Thread safety for cache operations
        self._cache_ttl = timedelta(minutes=30)  # Cache TTL for DB settings
        self._last_cache_refresh = datetime.now()

        # Ensure MODEL is always available
        if not hasattr(self, 'MODEL'):
            self.MODEL = Config.MODEL

        # Try to load domains from database
        self._load_domains_from_db()

        # Load settings from database if available
        self._load_settings_from_db()

        # If FORCE_DEFAULTS is True, overwrite the configuration with the default values
        if self.FORCE_DEFAULTS:
            self.__dict__.update({
                'MODEL': self.MODEL,
                'TEMPERATURE': self.TEMPERATURE,
                'MAX_ROUND': self.MAX_ROUND,
                'MAX_PRO_RUNS': self.MAX_PRO_RUNS,
                'WEB_SEARCH_ENABLED': self.WEB_SEARCH_ENABLED,
                'FINANCIAL_API_ENABLED': self.FINANCIAL_API_ENABLED,
                'INCLUDE_CITATIONS': self.INCLUDE_CITATIONS,
                'LIBRARIAN_ENABLED': self.LIBRARIAN_ENABLED
            })

        self.MAX_TOKENS = int(os.getenv('MAX_TOKENS', self.MAX_TOKENS))  # Load from .env if available

    def _load_domains_from_db(self) -> None:
        """Load domain lists from the database"""
        try:
            # Try to import required modules
            from database.db_config import get_db_session
            from database.models import Domain
            from sqlalchemy import inspect

            session = get_db_session()
            try:
                # Load trusted domains
                trusted_domains = session.query(Domain).filter(Domain.type == 'trusted').all()
                if trusted_domains:
                    self.SCRAPER_TRUSTED_DOMAINS = set(domain.domain for domain in trusted_domains)
                    logger.info(f"Loaded {len(self.SCRAPER_TRUSTED_DOMAINS)} trusted domains from database")

                # Load blocked domains
                blocked_domains = session.query(Domain).filter(Domain.type == 'blocked').all()
                if blocked_domains:
                    self.SCRAPER_BLOCKED_DOMAINS = set(domain.domain for domain in blocked_domains)
                    logger.info(f"Loaded {len(self.SCRAPER_BLOCKED_DOMAINS)} blocked domains from database")
            finally:
                session.close()

        except ImportError:
            logger.warning("Database modules not available, using default domain lists")
        except Exception as e:
            logger.error(f"Error loading domains from database: {str(e)}")


    def _load_settings_from_db(self) -> None:
        """Load settings from the database using SettingsService"""
        try:
            # Try to import required modules
            from database.db_config import engine
            from sqlalchemy import inspect

            # Create inspector from engine
            inspector = inspect(engine)

            # Check if the system_settings table exists
            if not inspector.has_table('system_settings'):
                logger.info("system_settings table does not exist, using defaults")
                return

            # Load all configuration keys that match class attributes
            for key in self.__dict__.keys():
                if key.startswith('_'):  # Skip private attributes
                    continue

                # Try to get from database via service
                value = SettingsService.get_setting(key)

                # If found, update the attribute
                if value is not None:
                    setattr(self, key, value)

            logger.info("Loaded settings from database via SettingsService")

        except ImportError:
            logger.warning("Database modules not available, using default settings")
        except Exception as e:
            logger.error(f"Error loading settings from database: {str(e)}")


    def get_setting(self, key: str, default=None) -> Any:
        """
        Get a setting value with database and cache support.
        
        Args:
            key: Setting key
            default: Default value if not found
            
        Returns:
            Setting value
        """
        # Check if FORCE_DEFAULTS is enabled
        if self.FORCE_DEFAULTS and hasattr(self, key):
            return getattr(self, key)
            
        # Check cache first
        cache_key = f"setting:{key}"
        with self._cache_lock:
            if cache_key in self._db_cache:
                cache_entry = self._db_cache[cache_key]
                if datetime.now() - cache_entry['timestamp'] < self._cache_ttl:
                    return cache_entry['value']
        
        # Try to get from database via service
        value = SettingsService.get_setting(key, default)
        
        # Update cache if value found
        if value is not None:
            with self._cache_lock:
                self._db_cache[cache_key] = {
                    'value': value,
                    'timestamp': datetime.now()
                }
            
        return value if value is not None else getattr(self, key, default)
    
    def set_setting(self, key: str, value: Any, description: str = None, category: str = None, metadata: Dict = None) -> bool:
        """
        Set a setting value with database support.
        
        Args:
            key: Setting key
            value: Value to set
            description: Optional setting description
            category: Optional setting category
            metadata: Optional metadata dictionary
            
        Returns:
            bool: True if successful, False otherwise
        """
        if self.FORCE_DEFAULTS:
            logger.warning(f"FORCE_DEFAULTS is enabled, setting {key} not saved to database")
            return False
            
        # Use the service to save to database
        success = SettingsService.set_setting(
            key=key,
            value=value,
            description=description,
            category=category,
            metadata=metadata
        )
        
        # Update cache if successful
        if success:
            cache_key = f"setting:{key}"
            with self._cache_lock:
                self._db_cache[cache_key] = {
                    'value': value,
                    'timestamp': datetime.now()
                }
            
            # Update instance attribute
            if hasattr(self, key):
                setattr(self, key, value)
                
        return success
        
    def get_setting_history(self, key: str) -> List[Dict]:
        """
        Get the history of a setting.
        
        Args:
            key: Setting key
            
        Returns:
            List[Dict]: List of historical values
        """
        # Use the service to get history
        return SettingsService.get_setting_history(key)
    
    def get_client_settings(self, client_ip: str) -> Dict:
        """Get settings for specific client IP"""
        if self.FORCE_DEFAULTS:
            return self._get_default_settings()
        
        # Try to get from database via service
        settings = SettingsService.get_client_settings(client_ip, self._get_default_settings())
        
        # If no settings found or error occurred, fall back to file storage
        if not settings or settings == self._get_default_settings():
            # Fall back to file storage
            ip_hash = hashlib.md5(client_ip.encode()).hexdigest()
            settings_file = os.path.join('user_settings', f'{ip_hash}-{client_ip}.json')
        
            try:
                if os.path.exists(settings_file):
                    with open(settings_file, 'r', encoding='utf-8') as f:
                        saved = json.load(f)
                        # Check if settings haven't expired
                        saved_time = datetime.fromisoformat(saved.get('timestamp', '2000-01-01'))
                        if datetime.now() - saved_time < self.settings_ttl:
                            return saved.get('settings', self._get_default_settings())
            except Exception as e:
                logger.error(f"Error reading settings file: {str(e)}")
        
        return settings
    
    def save_client_settings(self, client_ip: str, settings: Dict):
        """Save settings for specific client IP"""
        if self.FORCE_DEFAULTS:
            return
            
        # Try saving via service
        success = SettingsService.save_client_settings(client_ip, settings)
        
        # If failed, fall back to file storage
        if not success:
            # Ensure settings directory exists
            if not os.path.exists('user_settings'):
                os.makedirs('user_settings')
        
            # Save to disk
            ip_hash = hashlib.md5(client_ip.encode()).hexdigest()
            settings_file = os.path.join('user_settings', f'{ip_hash}-{client_ip}.json')
        
            try:
                save_data = {
                    'settings': settings,
                    'timestamp': datetime.now().isoformat()
                }
                with open(settings_file, 'w', encoding='utf-8') as f:
                    json.dump(save_data, f, indent=2)
                logger.info(f"Saved settings to file for client {client_ip}")
            except Exception as e:
                logger.error(f"Error saving settings to file: {str(e)}")

    def update_settings(self, settings: Dict):
        """Update configuration settings"""
        if not self.FORCE_DEFAULTS:
            self.TEMPERATURE = settings.get('temperature', self.TEMPERATURE)
            self.MAX_ROUND = settings.get('max_round', self.MAX_ROUND)
            self.WEB_SEARCH_ENABLED = settings.get('web_search_enabled', self.WEB_SEARCH_ENABLED)
            self.FINANCIAL_API_ENABLED = settings.get('financial_api_enabled', self.FINANCIAL_API_ENABLED)
            self.INCLUDE_CITATIONS = settings.get('include_citations', self.INCLUDE_CITATIONS)
            self.LIBRARIAN_ENABLED = settings.get('librarian_enabled', self.LIBRARIAN_ENABLED)
            
            # Save these settings to database for persistence
            try:
                for key, value in settings.items():
                    if hasattr(self, key.upper()):
                        self.set_setting(
                            key.upper(), 
                            value,
                            category="user_preferences",
                            metadata={"source": "update_settings", "updated_at": datetime.now().isoformat()}
                        )
            except Exception as e:
                logger.error(f"Error saving settings to database: {str(e)}")

    def _get_default_settings(self) -> Dict:
        """Get default settings"""
        return {
            'temperature': self.TEMPERATURE,
            'max_round': self.MAX_ROUND,
            'librarian_enabled': self.LIBRARIAN_ENABLED,
            'web_search_enabled': self.WEB_SEARCH_ENABLED,
            'include_citations': self.INCLUDE_CITATIONS
        }

    @property
    def llm_config(self) -> Dict:
        return {
            "config_list": [{
                "model": self.MODEL,
                "api_key": self.OPENAI_API_KEY
            }],
            "temperature": self.TEMPERATURE,
            "max_tokens": self.MAX_TOKENS
        }
        
    def clear_cache(self):
        """Clear the settings cache"""
        with self._cache_lock:
            self._db_cache = {}
            self._last_cache_refresh = datetime.now()