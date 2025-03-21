# Monkey patch must be the first import
from gevent import monkey
monkey.patch_all()  # Critical for gevent compatibility

import os
import sys
import json
import logging
import gevent
from functools import wraps
from flask import Flask, session, request, redirect, url_for
from flask_socketio import SocketIO
from flask_talisman import Talisman
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            # Store the requested URL for redirecting after login
            session['next_url'] = request.url
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

# Set Flask to use the new templates directory
app = Flask(__name__, template_folder=TEMPLATES_DIR)

print("Flask is looking for templates in:", app.template_folder)

# Fix JSON parsing by handling potential formatting issues
try:
    allowed_origins = os.getenv("PRODUCTION_ALLOWED_ORIGINS", '["http://localhost:5000"]')
    # Remove any trailing commas before parsing JSON
    allowed_origins = allowed_origins.replace(",]", "]")
    cors_origins = json.loads(allowed_origins)
except json.JSONDecodeError as e:
    print(f"Error parsing CORS origins: {e}. Using default value.")
    cors_origins = ["http://localhost:5000"]

limiter = Limiter(app)
socketio = SocketIO(app, 
    cors_allowed_origins=cors_origins,
    ping_timeout=360,
    ping_interval=45,
    async_mode='gevent',
    logger=True,
    engineio_logger=True,
    always_connect=True
)

if os.getenv("PRODUCTION_ENV", "False") == "True":
    Talisman(
        app,
        force_https=True,  # Force HTTPS in production
        strict_transport_security=True,
        session_cookie_secure=True,
        frame_options='ALLOW',
        content_security_policy={
            'default-src': "'self'",
            'script-src': [
                "'self'",
                "'unsafe-inline'",
                'cdnjs.cloudflare.com',
                'cdn.jsdelivr.net'
            ],
            'style-src': [
                "'self'",
                "'unsafe-inline'",
                'cdnjs.cloudflare.com',
                'fonts.googleapis.com',
                'cdn.jsdelivr.net',
                'fonts.googleapis.com',
                "https://cdnjs.cloudflare.com",
                "https://fonts.googleapis.com"
            ],
            'img-src': "'self' data: https:",
            'font-src': [
                "'self'",
                'cdnjs.cloudflare.com',
                'fonts.gstatic.com',
                'fonts.googleapis.com',
                'fonts.gstatic.com',
                "https://fonts.gstatic.com",
                'data:',
                'application/octet-stream'
            ],
            'connect-src': [
                "'self'",
                'wss://xswarm.webhop.me'
            ],
            'object-src': "'none'",
            'base-uri': "'self'",
            'worker-src': "'none'"
        },
        feature_policy={
            'geolocation': "'none'",
            'camera': "'none'",
            'microphone': "'none'"
        }
    )
else:
    # In non-production environments, you might disable or use a different configuration
    print("PRODUCTION_ENV is False: Skipping Talisman configuration.")

# Initialize configuration
from core import Config
config = Config()
app.config['SECRET_KEY'] = config.SECRET_KEY

# Configure logging
logging.basicConfig(
    level=logging.ERROR,
    stream=sys.stdout,  # Ensure that the output stream is stdout
    encoding='utf-8'    # Set the encoding to 'utf-8'
)
logger = logging.getLogger(__name__)