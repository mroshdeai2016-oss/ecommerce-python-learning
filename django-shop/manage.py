#!/usr/bin/env python
"""نقطة دخول أوامر Django: runserver, migrate, seed_demo ... إلخ."""
import os
import sys


def main():
    # نخبر Django أين توجد الإعدادات (config/settings.py)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Django غير مثبّت. فعّل الـ venv ثم: pip install -r requirements.txt"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
