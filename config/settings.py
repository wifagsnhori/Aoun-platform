
from pathlib import Path
import os
import dj_database_url


# ==================================================
# المسار الرئيسي للمشروع
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ==================================================
# إعدادات الأمان والتشغيل
# ==================================================

SECRET_KEY = os.environ.get(
    'SECRET_KEY',
    'django-insecure-local-development-only'
)

DEBUG = os.environ.get('DEBUG', 'True').lower() == 'true'

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        'ALLOWED_HOSTS',
        'localhost,127.0.0.1'
    ).split(',')
    if host.strip()
]

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        'CSRF_TRUSTED_ORIGINS',
        ''
    ).split(',')
    if origin.strip()
]

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')


# ==================================================
# التطبيقات
# ==================================================

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # تطبيقات منصة عون
    'accounts',
    'organizations',
    'orphans',
    'sponsors',
    'sponsorship_request',
    'sponsorships',
    'payments',
    'orphan_needs',
    'notifications',
    'dashboard',
    'platform_settings',

    # تطبيق تعدد المستأجرين
    'tenants.apps.TenantsConfig',
]


# ==================================================
# الوسائط البرمجية
# ==================================================

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',

    'whitenoise.middleware.WhiteNoiseMiddleware',

    'django.contrib.sessions.middleware.SessionMiddleware',

    'django.middleware.common.CommonMiddleware',

    'django.middleware.csrf.CsrfViewMiddleware',

    'django.contrib.auth.middleware.AuthenticationMiddleware',

'tenants.admin_middleware.AdminRoleMiddleware',


    # تحديد المستأجر الحالي
    'tenants.middleware.TenantMiddleware',

    'django.contrib.messages.middleware.MessageMiddleware',

    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


ROOT_URLCONF = 'config.urls'


# ==================================================
# إعداد القوالب
# ==================================================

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
                'platform_settings.context_processors.platform_settings',
            ],
        },
    },
]


WSGI_APPLICATION = 'config.wsgi.application'


# ==================================================
# قاعدة البيانات
# PostgreSQL على Render
# SQLite على الجهاز المحلي
# ==================================================

if os.environ.get('DATABASE_URL'):
    DATABASES = {
        'default': dj_database_url.config(
            conn_max_age=600,
            ssl_require=True
        )
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'aoun2.sqlite3',
        }
    }


# ==================================================
# التحقق من كلمات المرور
# ==================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# ==================================================
# اللغة والتوقيت
# ==================================================

LANGUAGE_CODE = 'ar'

TIME_ZONE = 'Africa/Khartoum'

USE_I18N = True

USE_TZ = True


# ==================================================
# الملفات الثابتة
# ==================================================

STATIC_URL = '/static/'

STATICFILES_DIRS = []

if (BASE_DIR / 'static').exists():
    STATICFILES_DIRS.append(BASE_DIR / 'static')

STATIC_ROOT = BASE_DIR / 'staticfiles'

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

WHITENOISE_MANIFEST_STRICT = False


# ==================================================
# ملفات الصور والمرفقات
# ==================================================

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# ==================================================
# البريد الإلكتروني
# ==================================================

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'


# ==================================================
# المستخدم المخصص
# ==================================================

AUTH_USER_MODEL = 'accounts.User'


# ==================================================
# إعدادات تسجيل الدخول
# ==================================================

LOGIN_URL = '/accounts/login/'

LOGIN_REDIRECT_URL = '/'

LOGOUT_REDIRECT_URL = '/accounts/login/'


# ==================================================
# إعدادات الجلسات والأمان
# ==================================================

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# ==================================================
# المفتاح الافتراضي للجداول الجديدة
# ==================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
