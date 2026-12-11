from pathlib import Path
import os
# المسار الرئيسي للمشروع
BASE_DIR = Path(__file__).resolve().parent.parent


# إعدادات الأمان والتشغيل
SECRET_KEY = os.environ.get('SECRET_KEY','django-insecure-local-development-only')

DEBUG = os.environ.get('DEBUG','True'.lower()=='true')

ALLOWED_HOSTS =os.environ.get('ALLOWED_HOSTS','localhost,127.0.0.1').split(',')


# التطبيقات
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
    'platform_settings'
]


# الوسائط البرمجية
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


ROOT_URLCONF = 'config.urls'


# إعداد القوالب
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


# قاعدة بيانات مستقلة لمنصة عون 2.0
import dj_database_url
if os.environ.get('DATABASE_URL'):
    DATABASES={
        'default':
dj_database_url.config(
        conn_max_age=600,
        ssl_require=True)}
else:
     DATABASES={
            'default':{
                 'ENGINE':
'django.db.backends.sqlite3',
            'NAME':BASE_DIR  /'aoun2.sqlite3',
            }
     }                 
            
# التحقق من كلمات المرور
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


# اللغة والتوقيت
LANGUAGE_CODE = 'ar'

TIME_ZONE = 'Africa/Khartoum'

USE_I18N = True

USE_TZ = True


# الملفات الثابتة
STATIC_URL = '/static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

STATIC_ROOT = BASE_DIR / 'staticfiles'


# ملفات الصور والمرفقات
MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# البريد الإلكتروني التجريبي
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'


# إعدادات المستخدم المخصص
AUTH_USER_MODEL = 'accounts.User'


# إعدادات تسجيل الدخول
LOGIN_URL = '/accounts/login/'

LOGIN_REDIRECT_URL = '/'

LOGOUT_REDIRECT_URL = '/accounts/login/'


# المفتاح الافتراضي للجداول الجديدة
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
