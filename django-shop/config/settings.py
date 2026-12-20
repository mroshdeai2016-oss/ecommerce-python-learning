"""
إعدادات مشروع Django.

القيم الافتراضية هنا للتعلم المحلي على جهازك. عند النشر على الإنترنت
لا نغيّر الكود، بل نضبط متغيرات بيئة على منصة الاستضافة:
  SECRET_KEY    مفتاح سرّي طويل عشوائي (لا يُكتب في الكود أبدًا)
  DJANGO_DEBUG  القيمة False
  ALLOWED_HOSTS دومين موقعك (مفصولة بفواصل لو أكثر من واحد)
  DATABASE_URL  رابط PostgreSQL (انظر قسم قاعدة البيانات تحت)
التفاصيل في ملف DEPLOY.md في المجلد الأب.
"""
import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

# BASE_DIR = مجلد المشروع (اللي فيه manage.py)
BASE_DIR = Path(__file__).resolve().parent.parent

# على جهازك: قيم تجريبية تشتغل فورًا. على الاستضافة: القيم الحقيقية
# تأتي من متغيرات البيئة، فلا يظهر أي سرّ داخل الكود أو GitHub.
SECRET_KEY = os.environ.get(
    "SECRET_KEY", "django-insecure-dev-only-change-me-for-production"
)
DEBUG = os.environ.get("DJANGO_DEBUG", "True").lower() in ("1", "true", "yes")
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("ALLOWED_HOSTS", "").split(",")
    if host.strip()
]
# منصة Render بتعرّف دومين موقعك في متغير جاهز، فنضيفه تلقائيًا
_render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if _render_host:
    ALLOWED_HOSTS.append(_render_host)

# التطبيقات المثبّتة: تطبيقات Django الجاهزة + تطبيقنا shop
INSTALLED_APPS = [
    "django.contrib.admin",          # لوحة الإدارة /admin/
    "django.contrib.auth",           # المستخدمون وتسجيل الدخول
    "django.contrib.contenttypes",
    "django.contrib.sessions",       # الـ session (نحفظ فيها السلة)
    "django.contrib.messages",       # رسائل "تمت الإضافة" إلخ
    "django.contrib.staticfiles",    # ملفات CSS/JS
    "shop",                          # تطبيق المتجر بتاعنا
]

# الـ Middleware: كود يشتغل على كل طلب قبل/بعد الـ view
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise بيقدّم ملفات CSS/JS في الإنتاج من نفس التطبيق،
    # لأن runserver (اللي بيقدّمها محليًا) لا يُستخدم عند النشر.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",  # يفعّل request.session
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",             # حماية الفورمات (CSRF)
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",  # يفعّل messages
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"  # أول ملف روابط يقرأه Django

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        # APP_DIRS=True يعني: دور على templates/ داخل كل تطبيق (shop/templates/)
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

# قاعدة البيانات: SQLite افتراضيًا، وPostgreSQL لو ضبطت DATABASE_URL.
#
# الفكرة التعليمية هنا: ده تقريبًا التغيير الوحيد اللي محتاجه Django
# عشان تنقل من SQLite إلى PostgreSQL. ملفات models.py وviews.py
# ما بتتغيرش خالص، لأن الـ ORM هو اللي بيترجم استعلامات بايثون
# (زي Product.objects.all()) إلى SQL مناسب لكل قاعدة بيانات،
# فبيخفي عنك اختلافات صياغة SQL بين القاعدتين.
#
# صيغة الرابط:
#   postgresql://user:password@host:port/dbname
#   └─ النوع      └─ المستخدم وكلمة السر  └─ عنوان السيرفر والمنفذ  └─ اسم القاعدة
# وكلمة postgres:// بديل مقبول لنفس المعنى (بعض خدمات الاستضافة تستخدمها).
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()

if DATABASE_URL:
    # بنحلّل الرابط يدويًا بـ urllib.parse من المكتبة القياسية،
    # بدل ما نضيف مكتبة خارجية زي dj-database-url — عشان تشوف
    # بنفسك الرابط بيتفكك إزاي لأجزائه.
    parsed = urlparse(DATABASE_URL)
    if parsed.scheme not in ("postgresql", "postgres"):
        raise ValueError(
            "DATABASE_URL لازم يبدأ بـ postgresql:// أو postgres:// "
            f"(اللي وصل: {parsed.scheme}://...)"
        )
    DATABASES = {
        "default": {
            # المحرك: بيقول لـ Django يكلّم PostgreSQL (عن طريق psycopg)
            "ENGINE": "django.db.backends.postgresql",
            # اسم قاعدة البيانات: الجزء بعد آخر "/" في الرابط
            "NAME": parsed.path.lstrip("/"),
            # unquote بتفك ترميز الرموز الخاصة (زي %40 بدل @)
            # لو كلمة السر فيها رموز مكتوبة بترميز URL
            "USER": unquote(parsed.username or ""),
            "PASSWORD": unquote(parsed.password or ""),
            "HOST": parsed.hostname or "localhost",
            "PORT": parsed.port or 5432,  # المنفذ الافتراضي لـ PostgreSQL
            # خدمات PostgreSQL السحابية بتطلب اتصالًا مشفّرًا وبتكتبه
            # في آخر الرابط: ?sslmode=require — بنمرّره للمحرك كما هو
            "OPTIONS": {
                key: values[0]
                for key, values in parse_qs(parsed.query).items()
                if key == "sslmode"
            },
        }
    }
else:
    # بدون DATABASE_URL: SQLite — ملف واحد db.sqlite3، ممتازة للتعلم
    # والتطوير المحلي لأنها مش محتاجة سيرفر ولا إعدادات.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "ar"          # لغة واجهة الأدمن
TIME_ZONE = "Africa/Cairo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"        # عنوان ملفات CSS في المتصفح
# مجلد تجميع ملفات CSS/JS عند النشر بأمر collectstatic،
# وWhiteNoise بيقدّمها منه. محليًا مش هتحتاج الأمر ده.
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
