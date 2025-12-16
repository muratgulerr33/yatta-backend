"""
Django settings for core project.
"""

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# .env dosyasını yükle (varsa)
env_path = BASE_DIR / '.env'
if env_path.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(env_path)
    except ImportError:
        # python-dotenv yüklü değilse, .env dosyasını manuel oku
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ.setdefault(key.strip(), value.strip())

# --- Güvenlik ---
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-@9o4wfn=_zu95xrc@%nz=#9+h1#tfkp@u063#=pc%wa+7ogp!y')
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
# ALLOWED_HOSTS env'den okunur (virgülle ayrılmış)
_allowed_hosts_env = os.getenv('ALLOWED_HOSTS', '')
# Local network'ten erişim için 0.0.0.0 veya local IP eklenebilir
# Örnek: ALLOWED_HOSTS = ['localhost', '127.0.0.1', '192.168.1.100']
ALLOWED_HOSTS = [host.strip() for host in _allowed_hosts_env.split(',')] if _allowed_hosts_env else ['api.yatta.com.tr', 'yatta.com.tr', '185.247.118.58', 'localhost', '127.0.0.1', '0.0.0.0']

# --- Uygulamalar ---
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'core',  # Core app (management commands için gerekli)
    'main_app',
    'accounts',
    'chat',
    'rtc',  # Real-time communication (LiveKit)

    # 3rd party apps
    'rest_framework',
    'rest_framework_simplejwt',  # JWT authentication için
    'corsheaders',
    'ai',
    'channels',  # WebSocket/Channels desteği
    
]

# --- Middleware ---
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'
ASGI_APPLICATION = "core.asgi.application"

# --- Veritabanı ---
# PostgreSQL için connection pooling ayarları (şu anda SQLite kullanılıyor)
# PostgreSQL'e geçiş için DATABASE_URL environment variable kullanılabilir

import os

# DATABASE_URL format: postgres://USER:PASSWORD@HOST:PORT/NAME
DATABASE_URL = os.getenv('DATABASE_URL', '')

if DATABASE_URL and DATABASE_URL.startswith('postgres://'):
    # PostgreSQL için connection pooling
    import dj_database_url
    DATABASES = {
        'default': dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=600,  # Connection pooling - 10 dakika
            conn_health_checks=True,  # Connection health checks
            ssl_require=False,  # SSL gerektirme (localhost için False)
        )
    }
else:
    # SQLite (development/fallback)
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Connection pooling ayarları (PostgreSQL için)
# Bu ayarlar dj_database_url tarafından otomatik uygulanır:
# - CONN_MAX_AGE: Connection'ların ne kadar süre saklanacağı (saniye)
# - CONN_HEALTH_CHECKS: Connection health kontrolü

# --- Parola Validasyonları ---
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# --- Uluslararası Ayarlar ---
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# --- Statik ve Medya Dosyaları ---
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# --- CORS Ayarları ---
# CORS allowed origins - env'den okunur, yoksa default değerler
_cors_origins_env = os.getenv('CORS_ALLOWED_ORIGINS', '')
if _cors_origins_env:
    CORS_ALLOWED_ORIGINS = [origin.strip() for origin in _cors_origins_env.split(',')]
else:
    CORS_ALLOWED_ORIGINS = [
        "http://127.0.0.1:3000",  # Local development
        "http://localhost:3000",  # Local development
        "http://192.168.1.26:3000",  # Local network (telefon test için)
        "https://app.yatta.com.tr",  # Production
        "https://yatta.com.tr",  # Production
    ]

# CORS credentials (cookie/authentication için) - env'den okunur
CORS_ALLOW_CREDENTIALS = os.getenv('CORS_ALLOW_CREDENTIALS', 'True').lower() == 'true'

# CORS headers
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]

# CSRF trusted origins - env'den okunur, yoksa local development için default
_csrf_origins_env = os.getenv('CSRF_TRUSTED_ORIGINS', '')
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in _csrf_origins_env.split(',')] if _csrf_origins_env else [
    "http://127.0.0.1:3000",  # Local development
    "http://127.0.0.1:8000",  # Local backend
    "http://localhost:3000",  # Local development
    "http://localhost:8000",  # Local backend
    "https://yatta.com.tr",  # Production
    "https://api.yatta.com.tr",  # Production
]

# --- Varsayılan Birincil Anahtar Alanı ---
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# --- E-posta Ayarları ---
# DEBUG=True ise console backend kullan (lokal test için)
if DEBUG:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
else:
    EMAIL_BACKEND = os.getenv(
        "EMAIL_BACKEND",
        "django.core.mail.backends.smtp.EmailBackend",
    )
EMAIL_HOST = os.getenv("EMAIL_HOST", "mail.yatta.com.tr")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() == "true"
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.getenv(
    "DEFAULT_FROM_EMAIL",
    'Destek - Yatta.com.tr <destek@yatta.com.tr>',
)
SERVER_EMAIL = os.getenv("SERVER_EMAIL", DEFAULT_FROM_EMAIL)
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "10"))
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", DEFAULT_FROM_EMAIL)

# --- REST Framework Ayarları ---
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'core.authentication.CookieJWTAuthentication',  # Cookie'den token oku (öncelikli)
        'rest_framework_simplejwt.authentication.JWTAuthentication',  # Header'dan token oku (fallback)
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# --- JWT Ayarları ---
from datetime import timedelta

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=24),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
    'TOKEN_TYPE_CLAIM': 'token_type',
}

# Channels Configuration
# Redis Channel Layer (multi-process ve restart sonrası state korunur)
REDIS_HOST = os.getenv('REDIS_HOST', '127.0.0.1')
REDIS_PORT = int(os.getenv('REDIS_PORT', '6379'))

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [(REDIS_HOST, REDIS_PORT)],
        },
    }
}

# LiveKit Configuration
LIVEKIT_URL = os.getenv('LIVEKIT_URL', 'wss://yatta-next-django-x7wy7sfs.livekit.cloud')
LIVEKIT_API_KEY = os.getenv('LIVEKIT_API_KEY', 'API38WQxzRE7jkZ')
LIVEKIT_API_SECRET = os.getenv('LIVEKIT_API_SECRET', 'bBIfxlJEG81H5ehHuvRWtQ4lIl1kHe3NfxxNUsq3xgVC')
