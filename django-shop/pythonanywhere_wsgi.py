"""
ملف WSGI الخاص بـ PythonAnywhere.

طريقة الاستخدام (التفاصيل في ../PYTHONANYWHERE.md):
1. في تبويب Web على PythonAnywhere افتح ملف الـ WSGI اللي عمله الموقع.
2. امسح محتواه والصق محتوى الملف ده مكانه.
3. بدّل كلمة USERNAME في كل مكان باسم المستخدم بتاعك على PythonAnywhere.
4. بدّل قيمة SECRET_KEY بنص طويل عشوائي من عندك، وما تشاركهوش مع حد.
"""
import os
import sys

# مجلد مشروع Django على PythonAnywhere (اللي فيه manage.py)
path = "/home/USERNAME/ecommerce-python-learning/django-shop"
if path not in sys.path:
    sys.path.insert(0, path)

# إعدادات الإنتاج: بتتقرأ في config/settings.py من متغيرات البيئة
os.environ["SECRET_KEY"] = "غيّر-النص-ده-لنص-طويل-عشوائي-سري"
os.environ["DJANGO_DEBUG"] = "False"
os.environ["ALLOWED_HOSTS"] = "USERNAME.pythonanywhere.com"
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
