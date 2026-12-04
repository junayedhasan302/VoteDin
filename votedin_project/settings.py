"""
VoteDin — Online Custom Voting System
Django Settings Configuration
"""
import os
import secrets
import socket
import sys
from pathlib import Path
from dotenv import load_dotenv

# Banglish Beginner Note:
# Normal Python e BASE_DIR mane project folder; kintu PyInstaller .exe banale
# templates/static thake sys._MEIPASS (BUNDLE_DIR) e, ar db.sqlite3/.env thake
# .exe er paser folder (BASE_DIR) e jaate user er data save thake!
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(getattr(sys, '_MEIPASS', BASE_DIR))
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
    BUNDLE_DIR = BASE_DIR

# Auto-create a local .env with a fresh SECRET_KEY if missing (e.g. first run on a new PC)
_env_path = BASE_DIR / '.env'
if not _env_path.exists():
    _env_path.write_text(
        f'SECRET_KEY={secrets.token_urlsafe(54)}\n'
        'DEBUG=False\n'
        'ALLOWED_HOSTS=127.0.0.1,localhost\n'
        'CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000\n'
        'VOTEDIN_HOST=127.0.0.1\n'
        'VOTEDIN_PORT=8000\n'
        'DB_ENGINE=sqlite3\n'
        'DB_NAME=db.sqlite3\n'
        'DEMO_QUICK_LOGIN=False\n',
        encoding='utf-8',
    )

# Load .env file if present
load_dotenv(_env_path)


def _env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ('1', 'true', 'yes', 'on')


def _env_list(name: str, default: str = '') -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(',') if item.strip()]


def _detect_local_lan_ips() -> list[str]:
    ips = set()
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith('127.'):
                ips.add(ip)
    except Exception:
        pass
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(('10.255.255.255', 1))
        ip = sock.getsockname()[0]
        if ip and not ip.startswith('127.'):
            ips.add(ip)
        sock.close()
    except Exception:
        pass
    return sorted(ips)


SECRET_KEY = os.getenv('SECRET_KEY')
if not SECRET_KEY:
    raise RuntimeError('SECRET_KEY must be set in .env before starting VoteDin.')

DEBUG = _env_bool('DEBUG', False)

VOTEDIN_HOST = os.getenv('VOTEDIN_HOST', '0.0.0.0')
VOTEDIN_PORT = int(os.getenv('VOTEDIN_PORT', '8000'))
VOTEDIN_LAN_SERVER_URL = os.getenv('VOTEDIN_LAN_SERVER_URL', 'http://127.0.0.1:8000')
VOTEDIN_WAITRESS_THREADS = int(os.getenv('VOTEDIN_WAITRESS_THREADS', '8'))

_lan_ips = _detect_local_lan_ips()
_configured_hosts = [h for h in _env_list('ALLOWED_HOSTS', '127.0.0.1,localhost') if h != '*']
ALLOWED_HOSTS = list(dict.fromkeys(_configured_hosts + ['127.0.0.1', 'localhost'] + _lan_ips))

_configured_origins = _env_list(
    'CSRF_TRUSTED_ORIGINS',
    'http://127.0.0.1:8000,http://localhost:8000',
)
_auto_origins = [f'http://{ip}:{VOTEDIN_PORT}' for ip in _lan_ips] + [
    f'http://127.0.0.1:{VOTEDIN_PORT}',
    f'http://localhost:{VOTEDIN_PORT}',
]
CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(_configured_origins + _auto_origins))

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # VoteDin Applications
    'core',
    'accounts',
    'voters',
    'elections',
    'candidates',
    'eligibility',
    'voting',
    'results',
    'notifications',
    'audit',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'core.middleware.PreferencesMiddleware',
]

ROOT_URLCONF = 'votedin_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BUNDLE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.votedin_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'votedin_project.wsgi.application'

# Database configuration (SQLite default; PostgreSQL-ready)
DB_ENGINE = os.getenv('DB_ENGINE', 'sqlite3').strip().lower()
if DB_ENGINE == 'postgresql':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('DB_NAME', 'votedin'),
            'USER': os.getenv('DB_USER', 'postgres'),
            'PASSWORD': os.getenv('DB_PASSWORD', ''),
            'HOST': os.getenv('DB_HOST', '127.0.0.1'),
            'PORT': os.getenv('DB_PORT', '5432'),
            'CONN_MAX_AGE': 60,
        }
    }
else:
    sqlite_name = os.getenv('DB_NAME', 'db.sqlite3')
    sqlite_path = Path(sqlite_name)
    if not sqlite_path.is_absolute():
        sqlite_path = BASE_DIR / sqlite_path
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': sqlite_path,
            'OPTIONS': {
                'timeout': 30,
            },
        }
    }

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Authentication URLs
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/dashboard/'
LOGOUT_REDIRECT_URL = '/accounts/login/'

# Session & Security settings
SESSION_COOKIE_AGE = int(os.getenv('SESSION_COOKIE_AGE', '3600'))
SESSION_IDLE_TIMEOUT_SECONDS = int(os.getenv('SESSION_IDLE_TIMEOUT_SECONDS', '1800'))
SESSION_SAVE_EVERY_REQUEST = False
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'
X_FRAME_OPTIONS = 'SAMEORIGIN'
SECURE_CONTENT_TYPE_NOSNIFF = True

# Login rate limiting & local presentation quick-login
LOGIN_RATE_LIMIT_MAX_ATTEMPTS = int(os.getenv('LOGIN_RATE_LIMIT_MAX_ATTEMPTS', '5'))
LOGIN_RATE_LIMIT_WINDOW_SECONDS = int(os.getenv('LOGIN_RATE_LIMIT_WINDOW_SECONDS', '300'))
DEMO_QUICK_LOGIN = _env_bool('DEMO_QUICK_LOGIN', False)

# File Upload limits & security
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # 5 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
ALLOWED_DOCUMENT_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.pdf'}

# Internationalization
LANGUAGE_CODE = 'en-us'
DEFAULT_UI_LANGUAGE = os.getenv('DEFAULT_LANGUAGE', 'en')
TIME_ZONE = os.getenv('TIME_ZONE', 'Asia/Dhaka')
USE_I18N = True
USE_TZ = True

# Static & Media files
STATIC_URL = '/static/'
STATICFILES_DIRS = [BUNDLE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
WHITENOISE_USE_FINDERS = True
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Backup directory (strictly outside static and media)
_backup_dir = Path(os.getenv('BACKUP_DIR', 'backups'))
BACKUP_DIR = _backup_dir if _backup_dir.is_absolute() else (BASE_DIR / _backup_dir)
AUTO_BACKUP_ON_SERVER_START = _env_bool('AUTO_BACKUP_ON_SERVER_START', True)

# Email settings (development console backend by default; SMTP via env)
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = os.getenv('EMAIL_HOST', '')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_USE_TLS = _env_bool('EMAIL_USE_TLS', True)
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'noreply@votedin.local')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '[%(asctime)s] %(levelname)s %(name)s: %(message)s',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
}
