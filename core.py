# Apply Eventlet monkey patching as the very first import (if needed)
# import eventlet
# eventlet.monkey_patch()

# -----------------------------
# Core Flask and Extensions
# -----------------------------
from venv import logger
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
from services.redis_manager import RedisManager
from templates.tools.domain_monitoring import DOMAIN_MONITORING_TEMPLATE

# -----------------------------
# Optional Autogen Import
# -----------------------------
import autogen

# -----------------------------
# Database Initialization
# -----------------------------
try:
    import sys
    import os
    
    # Add project root to path to ensure correct imports
    project_root = os.path.dirname(os.path.abspath(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    # Now import database modules but don't initialize yet
    from database.connection import get_db, engine, Base
    from database.models import User, Analysis, ApiLog, CacheEntry, SystemSetting
    from database.settings_manager import SettingsManager
    
    # We'll initialize the database later in app.py, not here
    logger.info("Database modules imported successfully")
    
except ImportError as e:
    logger.warning(f"Database modules not found: {str(e)}. Database functionality will be disabled.")
except Exception as e:
    logger.error(f"Database initialization error: {str(e)}")
    

# Settings interface for backward compatibility
class Settings:
    """
    Settings interface that provides backward compatibility with Config class.
    Uses the database-backed SettingsManager for configuration values.
    
    This class provides a transition layer between file-based Config and 
    database-backed SettingsManager.
    """
    
    @staticmethod
    def get(key, default=None, type_hint=None):
        """Get a configuration value from database settings."""
        try:
            return SettingsManager.get(key, default, type_hint)
        except (NameError, ImportError):
            # Fall back to Config if SettingsManager is not available
            config = Config()
            return getattr(config, key, default)
    
    @staticmethod
    def set(key, value, user_id=None):
        """Set a configuration value in database settings."""
        try:
            return SettingsManager.set(key, value, user_id)
        except (NameError, ImportError):
            # Fall back to in-memory update if SettingsManager is not available
            logger.warning(f"SettingsManager not available, setting {key} only in memory")
            setattr(Config, key, value)
            return True
        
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

@dataclass
class Config:
    """Configuration settings"""
    OPENAI_API_KEY: str = os.getenv(
        'OPENAI_API_KEY',
        'your-openAI-key'
    )
    MODEL: str = "gpt-4o-mini"
    TEMPERATURE: float = 0.8
    MAX_ROUND: int = 7
    MAX_PRO_RUNS: int = 3

    # Sensitive credentials (now loaded from the .env file)
    ADMIN_PASSWORD: str = os.getenv('ADMIN_PASSWORD', "Your password here")
    LOGIN_TIMEOUT: int = 3600  # Session timeout in seconds (1 hour)
    
    MODE: str = "project"
    WEB_SEARCH_ENABLED: bool = True
    FINANCIAL_API_ENABLED: bool = True
    INCLUDE_CITATIONS: bool = False
    LIBRARIAN_ENABLED: bool = False
    FORCE_DEFAULTS: bool = False

    KEYWORD_EXTRACTION_METHOD: str = "combined"
    ENABLE_CHAT_EXTRACTION: bool = True

    SECRET_KEY: str = field(default_factory=lambda: os.getenv(
        'SECRET_KEY',
        'your-secret-key'
    ))
    ASSISTANT_ID: str = field(default_factory=lambda: os.getenv(
        'ASSISTANT_ID',
        'your-secret-key'
    ))
    VECTOR_STORE_IDS: List[str] = field(default_factory=lambda: os.getenv(
        'VECTOR_STORE_IDS',
        'your-secret-key'
    ).split(','))
    GOOGLE_API_KEY: str = os.getenv(
        'GOOGLE_API_KEY',
        'your-secret-key'
    )
    GOOGLE_SEARCH_ENGINE_ID: str = os.getenv(
        'GOOGLE_SEARCH_ENGINE_ID',
        'your-secret-key'
    )

    # WebScraper specific settings (non-sensitive)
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

    SCRAPER_MIN_CONTENT_LENGTH: int = 500
    SCRAPER_MAX_SPECIAL_CHAR_RATIO: float = 0.3
    SCRAPER_MIN_AVG_WORD_LENGTH: float = 2.0
    SCRAPER_MAX_AVG_WORD_LENGTH: float = 15.0
    SCRAPER_EXCERPT_LENGTH: int = 2500
    SCRAPER_RATE_LIMIT_DELAY: int = 0.5
    SCRAPER_MAX_WORKERS: int = 5

    WORKOS_CLIENT_ID: str = os.getenv('WORKOS_CLIENT_ID', "client_01JCK9X6Q9P4TRMB7RR5V41NGS")
    WORKOS_API_KEY: str = os.getenv('WORKOS_API_KEY', "sk_test_a2V5XzAxSkNLOVg2MFZKUllFQUVERkc1MkQ1R0gxLHRzNjlLdjNJaXd3ZTlrWTZHa3Q0cHpYNG0")
    WORKOS_REDIRECT_URI: str = "http://localhost:3000/callback"
    WORKOS_COOKIE_PASSWORD: str = os.getenv('WORKOS_COOKIE_PASSWORD', "Kokotko123+")

    FINANCIAL_API_KEY: str = os.getenv('FINANCIAL_API_KEY', 'OSHC4FF9403H6FH6')

    # Define default CSP settings (non-sensitive)
    SECURITY_HEADERS_ENABLED: bool = False
    CONTENT_SECURITY_POLICY: Dict = field(default_factory=lambda: {
        'default-src': "'self'",
        'script-src': ["'self'", "'unsafe-inline'", 'cdnjs.cloudflare.com'],
        'style-src': ["'self'", "'unsafe-inline'", 'cdnjs.cloudflare.com', 'fonts.googleapis.com'],
        'img-src': "'self' data: https:",
        'font-src': ["'self'", 'cdnjs.cloudflare.com', 'fonts.gstatic.com', 'fonts.googleapis.com'],
        'connect-src': "'self'"
    })
    
    # Define default feature policy (non-sensitive)
    FEATURE_POLICY: Dict = field(default_factory=lambda: {
        'geolocation': "'none'",
        'camera': "'none'",
        'microphone': "'none'"
    })

    def __post_init__(self):
        """Initialize additional attributes after dataclass initialization"""
        self.settings_cache = {}  # Store settings per IP
        self.settings_ttl = timedelta(hours=160)  # Settings validity period

        # Ensure MODEL is always available
        if not hasattr(self, 'MODEL'):
            self.MODEL = Config.MODEL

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


    def initialize_redis(self):
        """Initialize Redis connection from environment variables"""
        redis_host = os.getenv('REDIS_HOST', 'localhost')
        redis_port = int(os.getenv('REDIS_PORT', '6379'))
        redis_db = int(os.getenv('REDIS_DB', '0'))
        redis_password = os.getenv('REDIS_PASSWORD', None)

        # Initialize Redis manager
        try:
            self.redis = RedisManager.get_instance(
                host=redis_host,
                port=redis_port,
                db=redis_db,
                password=redis_password,
                socket_timeout=3,
                socket_keepalive=True
            )
            if self.redis.ping():
                logger.info(f"Redis connected successfully at {redis_host}:{redis_port}")
                return True
            else:
                logger.warning(f"Redis connection test failed at {redis_host}:{redis_port}")
                return False
        except Exception as e:
            logger.error(f"Redis initialization error: {str(e)}")
            self.redis = None
            return False        

    def test_redis_on_startup():
        if hasattr(config, 'redis') and config.redis:
            redis = config.redis
            logger.info("Testing Redis connection...")

            # Test basic operations
            connected = redis.ping()
            logger.info(f"Redis connection: {'SUCCESSFUL' if connected else 'FAILED'}")

            if connected:
                # Test cache operations
                test_key = "startup:test"
                test_data = {"test": True, "timestamp": datetime.now().isoformat()}

                redis.set(test_key, test_data, ttl=60)
                data, hit = redis.get(test_key)

                logger.info(f"Redis test - Set and Get: {'SUCCESS' if hit else 'FAILED'}")
                logger.info(f"Redis test data: {data}")

                # Clean up
                redis.invalidate(test_key)
        else:
            logger.warning("Redis is not configured or not available")
 
 
    def get_client_settings(self, client_ip: str) -> Dict:
        """Get settings for specific client IP with Redis caching"""
        if self.FORCE_DEFAULTS:
            return self._get_default_settings()
        
        # Try to get from Redis cache first if available
        if hasattr(self, 'redis') and self.redis:
            cache_key = self.redis.generate_key('client_settings', client_ip)
            cached_settings, hit = self.redis.get(cache_key)
            
            if hit and cached_settings:
                logger.debug(f"Retrieved client settings from Redis cache for {client_ip}")
                return cached_settings
        
        # Try loading from disk if not in Redis
        ip_hash = hashlib.md5(client_ip.encode()).hexdigest()
        settings_file = os.path.join('user_settings', f'{ip_hash}-{client_ip}.json')
    
        try:
            if os.path.exists(settings_file):
                with open(settings_file, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    # Check if settings haven't expired
                    saved_time = datetime.fromisoformat(saved.get('timestamp', '2000-01-01'))
                    if datetime.now() - saved_time < self.settings_ttl:
                        # Store in Redis for next time if Redis available
                        if hasattr(self, 'redis') and self.redis:
                            self.redis.set(
                                cache_key, 
                                saved.get('settings', self._get_default_settings()),
                                data_type='user_settings'
                            )
                        return saved.get('settings', self._get_default_settings())
        except Exception as e:
            logging.error(f"Error reading settings file: {str(e)}")
    
        # Return defaults if no valid settings found
        return self._get_default_settings()
    
    
    def save_client_settings(self, client_ip: str, settings: Dict):
        """Save settings for specific client IP with Redis caching"""
        if self.FORCE_DEFAULTS:
            return
        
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
                
            # Save to Redis if available
            if hasattr(self, 'redis') and self.redis:
                cache_key = self.redis.generate_key('client_settings', client_ip)
                self.redis.set(cache_key, settings, data_type='user_settings')
        except Exception as e:
            logging.error(f"Error saving settings: {str(e)}")


    def update_settings(self, settings: Dict):
        """
        Update configuration settings with more comprehensive validation
        """
        if not self.FORCE_DEFAULTS:
            # Web Search Configuration
            self.WEB_SEARCH_ENABLED = settings.get(
                'web_search_enabled', 
                self.WEB_SEARCH_ENABLED
            )
            
            # Financial API Configuration
            self.FINANCIAL_API_ENABLED = settings.get(
                'financial_api_enabled', 
                self.FINANCIAL_API_ENABLED
            )
            
            # Citation Configuration
            self.INCLUDE_CITATIONS = settings.get(
                'include_citations', 
                self.INCLUDE_CITATIONS
            )
            
            # Librarian Agent Configuration
            self.LIBRARIAN_ENABLED = settings.get(
                'librarian_enabled', 
                self.LIBRARIAN_ENABLED
            )
            
            # Temperature and Model Settings
            self.TEMPERATURE = float(settings.get(
                'temperature', 
                self.TEMPERATURE
            ))
            
            self.MODEL = settings.get(
                'model', 
                self.MODEL
            )
            
            # Update max rounds with validation
            max_round = int(settings.get('max_round', self.MAX_ROUND))
            self.MAX_ROUND = min(max_round, 10)  # Enforce maximum limit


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
            "temperature": self.TEMPERATURE
        }

# Example usage:
if __name__ == "__main__":
    config = Config()
    print("LLM Config:", config.llm_config)