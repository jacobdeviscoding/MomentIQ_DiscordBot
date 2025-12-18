from pathlib import Path
import dj_database_url
from environs import Env


BASE_DIR = Path(__file__).resolve().parent.parent


env = Env()
env.read_env()


ENV = env.str("ENV")
SECRET_KEY = env.str("SECRET_KEY")
DATABASE_URL = env.str("DATABASE_URL")
BASE_URL = env.str("BASE_URL")
AUTH_URL = env.str("AUTH_URL")
TOKEN_URL = env.str("TOKEN_URL")
TIKTOK_REFRESH_URL = env.str("TIKTOK_REFRESH_URL")
APP_SECRET = env.str("APP_SECRET")
APP_KEY = env.str("APP_KEY")
CREATOR_AUTH_WITH_APP_URL = env.str("CREATOR_AUTH_WITH_APP_URL")
API_BASE_URL = env.str("API_BASE_URL")
SWAGGER_ENABLE = env.bool("SWAGGER_ENABLE")
# EXTERNAL_DB_URL = env.str("EXTERNAL_DB_URL")

# Replit PostgreSQL Database URL for syncing auth data
REPLIT_DATABASE_URL = env.str("REPLIT_DATABASE_URL", "")
# Replit encryption key for encrypting tokens before sync (must be 32+ characters)
REPLIT_ENCRYPTION_KEY = env.str("REPLIT_ENCRYPTION_KEY", "")


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # local apps
    "core",
    "tiktok",
    # third-party apps
    "rest_framework",
    "drf_spectacular",
]

MIDDLEWARE = [
    "core.middleware.BotBlockerMiddleware",  # Add bot blocker first
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

# Disable automatic slash appending to prevent POST->GET redirects
APPEND_SLASH = False

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
AUTH_USER_MODEL = "core.User"


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases
DATABASES = {
    "default": dj_database_url.config(default=DATABASE_URL),
    # "external_db": dj_database_url.config(default=EXTERNAL_DB_URL),
}


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/
LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/Los_Angeles"
USE_I18N = True
USE_TZ = True


# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

CSRF_TRUSTED_ORIGINS = [
    "https://api.bemomentiq.com",
]


SPECTACULAR_SETTINGS = {
    "TITLE": "Discord Bot APIs",
    "DESCRIPTION": "APIs for Discord Bot",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# Logging configuration to reduce bot/scanner noise
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'filters': {
        'ignore_404_bots': {
            '()': 'django.utils.log.CallbackFilter',
            'callback': lambda record: not (
                record.status_code == 404 and any(path in record.getMessage() for path in [
                    '/.env', '/.git/', '/phpinfo', '/favicon.ico', '/robots.txt',
                    '/sitemap.xml', '/cgi-bin/', '/owa/', '/admin/', '/webui/',
                    '/_profiler/', '/geoserver/', '/ReportServer', '/wiki'
                ])
            )
        }
    },
    'handlers': {
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'filters': ['ignore_404_bots'],
        },
    },
    'loggers': {
        'django.request': {
            'handlers': ['console'],
            'level': 'WARNING',  # Only show warnings and errors, not 404s
            'propagate': False,
        },
    },
}

# Discord Bot API URL
# Use '172.17.0.1' (Docker gateway) when running Django in Docker on Linux
# Use 'localhost' when running Django directly on the host
# Can override with DISCORD_BOT_API_URL environment variable
DISCORD_BOT_API_URL = env.str('DISCORD_BOT_API_URL', 'http://172.17.0.1:53134')

# Discord OAuth2 settings for user authentication
DISCORD_CLIENT_ID = env.str('DISCORD_CLIENT_ID', '')
DISCORD_CLIENT_SECRET = env.str('DISCORD_CLIENT_SECRET', '')
DISCORD_OAUTH_REDIRECT_URI = env.str('DISCORD_OAUTH_REDIRECT_URI', 'https://api.bemomentiq.com/v1/tiktok/auth/discord-callback/')
