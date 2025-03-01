# Apply Eventlet monkey patching as the very first import
# import eventlet
# eventlet.monkey_patch()

# Core Flask and Flask extensions
from flask import Flask, request, render_template_string, flash, jsonify, send_file, session, redirect, url_for, render_template, make_response, send_from_directory
from flask import send_from_directory
from flask_socketio import SocketIO, emit
from flask_talisman import Talisman
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Standard libraries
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
from datetime import datetime, timedelta
from dataclasses import dataclass, field

# Web scraping and networking
import requests
from bs4 import BeautifulSoup

# OpenAI SDK
from openai import OpenAI

# Text processing and sanitization
import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from collections import Counter, defaultdict
import yake
import bleach
from bleach.css_sanitizer import CSSSanitizer
import tinycss2

# Markdown rendering
import markdown

# Debugging and traceback handling
import traceback

# Domain monitoring and templating
from typing_extensions import override
from templates.tools.domain_monitoring import DOMAIN_MONITORING_TEMPLATE

# Commented out for potential conflicts; verify need
# import workos
# import agent_functions  # agent functions

# Optional autogen import
import autogen

# Ensure required directories exist
LOGS_DIR = 'logs'
if not os.path.exists(LOGS_DIR):
    os.makedirs(LOGS_DIR)


# Function to generate log filename
def generate_log_filename():
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    random_str = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
    filename = f"log_{timestamp}_{random_str}.txt"
    return os.path.join(LOGS_DIR, filename)

def generate_random_string(length=16):
    # Define the character pool: uppercase, lowercase letters and digits
    characters = string.ascii_letters + string.digits
    # Use random.choices to select 'length' characters from the pool
    random_string = ''.join(random.choices(characters, k=length))
    return random_string

# -----------------------------------
# Configuration Settings
# -----------------------------------

@dataclass
class Config:
    """Configuration settings"""
    OPENAI_API_KEY: str = os.getenv('OPENAI_API_KEY', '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')
    MODEL: str = "gpt-4o-mini"
    TEMPERATURE: float = 0.8
    MAX_ROUND: int = 7
    MAX_PRO_RUNS: int = 3

    ADMIN_PASSWORD = "Volibear2222"  # Change this to your desired password
    LOGIN_TIMEOUT = 3600  # Session timeout in seconds (1 hour)
    
    MODE: str = "project"
    WEB_SEARCH_ENABLED: bool = True
    FINANCIAL_API_ENABLED: bool = True
    INCLUDE_CITATIONS: bool = False
    LIBRARIAN_ENABLED: bool = True
    FORCE_DEFAULTS: bool = False

    SECRET_KEY: str = field(default_factory=lambda: os.getenv('SECRET_KEY', 'your-nla5xu5WdvWSqEjd8wsPnTlJtB5iXZTY1cuhcRQo798AGov9XycghxB8t5hB82SNlxGSqSDUTET3BlbkFJLIxGq8wpC2K-key'))
    ASSISTANT_ID: str = field(default_factory=lambda: os.getenv('ASSISTANT_ID', 'asst_a2rbz1zXNB691acwLF9vsCng'))
    VECTOR_STORE_IDS: List[str] = field(default_factory=lambda: os.getenv('VECTOR_STORE_IDS', 'vs_ECcEhMjKPr3sMw7EOD3MfnaZ').split(','))  # Comma-separated IDs
    GOOGLE_API_KEY: str = os.getenv('GOOGLE_API_KEY', 'AIzaSyBkNjKsyVnhsOjwkMM4KT0juEwK9ZeH1ao')
    GOOGLE_SEARCH_ENGINE_ID: str = os.getenv('GOOGLE_SEARCH_ENGINE_ID', '134c38d750ae84760')

    KEYWORD_EXTRACTION_METHOD: str = "combined"
    ENABLE_CHAT_EXTRACTION: bool = True

    # WebScraper specific settings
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
    SCRAPER_RATE_LIMIT_DELAY: int = 2

    WORKOS_CLIENT_ID="client_01JCK9X6Q9P4TRMB7RR5V41NGS"
    WORKOS_API_KEY="sk_test_a2V5XzAxSkNLOVg2MFZKUllFQUVERkc1MkQ1R0gxLHRzNjlLdjNJaXd3ZTlrWTZHa3Q0cHpYNG0"
    WORKOS_REDIRECT_URI="http://localhost:3000/callback"
    WORKOS_COOKIE_PASSWORD="Kokotko123+"

    FINANCIAL_API_KEY: str = os.getenv('FINANCIAL_API_KEY', 'OSHC4FF9403H6FH6')
    
    
    # Define default CSP settings
    SECURITY_HEADERS_ENABLED = False
    CONTENT_SECURITY_POLICY: Dict = field(default_factory=lambda: {
        'default-src': "'self'",
        'script-src': ["'self'", "'unsafe-inline'", 'cdnjs.cloudflare.com'],
        'style-src': ["'self'", "'unsafe-inline'", 'cdnjs.cloudflare.com', 'fonts.googleapis.com'],
        'img-src': "'self' data: https:",
        'font-src': ["'self'", 'cdnjs.cloudflare.com', 'fonts.gstatic.com', 'fonts.googleapis.com'],
        'connect-src': "'self'"
    })
    
    # Define default feature policy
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

    def get_client_settings(self, client_ip: str) -> Dict:
        """Get settings for specific client IP"""
        if self.FORCE_DEFAULTS:
            return self._get_default_settings()
    
        # Try loading from disk first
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
            logging.error(f"Error reading settings file: {str(e)}")
    
        # Return defaults if no valid settings found
        return self._get_default_settings()
    
    def save_client_settings(self, client_ip: str, settings: Dict):
        """Save settings for specific client IP"""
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
        except Exception as e:
            logging.error(f"Error saving settings: {str(e)}")
    
    def update_settings(self, settings: Dict):
        """Update configuration settings"""
        if not self.FORCE_DEFAULTS:
            # self.MODEL = settings.get('model', self.MODEL)
            self.TEMPERATURE = settings.get('temperature', self.TEMPERATURE)
            self.MAX_ROUND = settings.get('max_round', self.MAX_ROUND)
            self.WEB_SEARCH_ENABLED = settings.get('web_search_enabled', self.WEB_SEARCH_ENABLED)
            self.FINANCIAL_API_ENABLED = settings.get('financial_api_enabled', self.FINANCIAL_API_ENABLED)
            self.INCLUDE_CITATIONS = settings.get('include_citations', self.INCLUDE_CITATIONS)
            self.LIBRARIAN_ENABLED = settings.get('librarian_enabled', self.LIBRARIAN_ENABLED)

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