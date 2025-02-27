from core import *

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            # Store the requested URL for redirecting after login
            session['next_url'] = request.url
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 👈 Move TWO levels up
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")  # 👈 Now looking TWO LEVELS UP

# Set Flask to use the new templates directory
app = Flask(__name__, template_folder=TEMPLATES_DIR)

print("Flask is looking for templates in:", app.template_folder)

limiter = Limiter(app)
socketio = SocketIO(app, 
    cors_allowed_origins=["https://xswarm.webhop.me", "http://192.168.50.166:5008", "https://procureai.tech"],
    ping_timeout=360,
    ping_interval=45,
    async_mode='eventlet',
    logger=True,
    engineio_logger=True,
    always_connect=True
)

''' Talisman(
    app,
    force_https=False,  # Force HTTPS (set to True in production)
    strict_transport_security=True,  # Enable HSTS (set to True in production)
    session_cookie_secure=True,  # Secure session cookies (set to True in production)
    frame_options='ALLOW',
    content_security_policy={
        'default-src': "'self'",
        'script-src': [
            "'self'",
            "'unsafe-inline'",  # Allow inline scripts (risky; avoid in production)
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
            'wss://xswarm.webhop.me'  # Allow WebSocket connections to this domain
        ],
        'object-src': "'none'",  # Recommended security practice
        'base-uri': "'self'",    # Recommended security practice
        'worker-src': "'none'"   # Recommended security practice
    },
    feature_policy={
        'geolocation': "'none'",
        'camera': "'none'",
        'microphone': "'none'"
    }
) '''

# Initialize configuration
config = Config()
app.config['SECRET_KEY'] = config.SECRET_KEY

# Configure logging
logging.basicConfig(
    level=logging.ERROR,
    stream=sys.stdout,  # Ensure that the output stream is stdout
    encoding='utf-8'    # Set the encoding to 'utf-8'
)
logger = logging.getLogger(__name__)