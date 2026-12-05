"""
Settings for my Local Art Archive project.

I read most of the secret or server specific values from environment
variables, so the same code works on my laptop, in Docker and on Render.
"""

import os
from pathlib import Path

import dj_database_url

# The folder that has manage.py in it.
BASE_DIR = Path(__file__).resolve().parent.parent

# On Render I set SECRET_KEY as an environment variable.
# The default here is only for running the project on my own computer.
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-secret-key-change-me")

# DEBUG is on unless I say "False" in the environment.
DEBUG = os.environ.get("DEBUG", "True") == "True"

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0"]

# Render gives me the public host name in this variable, so I add it here.
RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)
    CSRF_TRUSTED_ORIGINS = ["https://" + RENDER_HOST]


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Django REST framework for my small API, and drf-spectacular to make the
    # OpenAPI description and the Swagger UI page from my API code.
    "rest_framework",
    "drf_spectacular",
    # My own app, everything about craft entries lives here.
    "archive",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise serves my CSS and JS files on Render without nginx.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "localart.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # I keep all my templates in one "templates" folder at the top.
        "DIRS": [BASE_DIR / "templates"],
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

WSGI_APPLICATION = "localart.wsgi.application"


# Database
# Locally I use SQLite because it needs no setup.
# On Render and in Docker, DATABASE_URL points to PostgreSQL.
DATABASES = {
    "default": dj_database_url.config(
        default="sqlite:///" + str(BASE_DIR / "db.sqlite3"),
        conn_max_age=600,
    )
}


# Django checks passwords with these rules and stores them hashed (NFR-3).
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


LANGUAGE_CODE = "en-us"
TIME_ZONE = "Europe/Istanbul"
USE_I18N = True
USE_TZ = True


# Static files (my CSS and JS)
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
# On Render (DEBUG off) WhiteNoise compresses the files and adds a hash to the
# file names, so browsers can cache them. Locally I keep the simple storage,
# so I do not need to run collectstatic after every change.
if DEBUG:
    STATIC_BACKEND = "django.contrib.staticfiles.storage.StaticFilesStorage"
else:
    STATIC_BACKEND = "whitenoise.storage.CompressedManifestStaticFilesStorage"
# Uploaded photos are saved in the database, not on the disk. On the free
# Render plan the disk is reset when the server sleeps or deploys again, and
# the photos were lost (see archive/storage.py).
STORAGES = {
    "default": {"BACKEND": "archive.storage.DatabaseStorage"},
    "staticfiles": {"BACKEND": STATIC_BACKEND},
}

# The photos have URLs like /media/entries/kilim.jpg (see archive/urls.py).
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Images can be at most 5 MB (NFR-4).
MAX_IMAGE_SIZE = 5 * 1024 * 1024

# The map tiles come from OpenStreetMap, and their usage policy blocks tile
# requests without a Referer ("Access blocked"). Django's default policy
# "same-origin" sends no Referer to other sites, so the map was empty for new
# visitors. With this policy other sites only see the site address, not the
# full page URL.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# My own friendly page instead of Django's technical "CSRF verification failed".
CSRF_FAILURE_VIEW = "archive.views.csrf_failure"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Where Django sends people after login and logout.
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "home"


# ---------- API (Django REST framework) ----------

REST_FRAMEWORK = {
    # Everyone can read. Writing (for example a comment) needs a login.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticatedOrReadOnly"],
    # Session = logged in on the website. Basic = username and password in
    # the request, so I can try the API with cURL.
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
    ],
    # Lists come in pages of 20, so a big list does not slow down the server.
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

# The title and text at the top of the Swagger page.
SPECTACULAR_SETTINGS = {
    "TITLE": "Local Art Archive API",
    "DESCRIPTION": (
        "Read the craft entries, craft types, categories and tags of the archive. "
        "Logged-in users can also write comments."
    ),
    "VERSION": "0.2.0",
    # I fix the Swagger UI version, so the page does not change by itself.
    "SWAGGER_UI_DIST": "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.36.0",
    "SWAGGER_UI_FAVICON_HREF": "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.36.0/favicon-32x32.png",
}
