"""
أمر إداري لزرع المنتجات التجريبية الستة:
    python manage.py seed_demo

أي ملف داخل management/commands/ بيتحول تلقائيًا لأمر manage.py
باسم الملف نفسه. و get_or_create معناها: هات المنتج لو موجود،
وأنشئه لو مش موجود — فتشغيل الأمر مرتين لا يكرر المنتجات.
"""
from decimal import Decimal

from django.core.management.base import BaseCommand

from shop.models import Product

PRODUCTS = [
    {
        "name": "سماعات لاسلكية",
        "emoji": "🎧",
        "description": "سماعات بلوتوث بصوت نقي وبطارية تدوم حتى 30 ساعة مع علبة الشحن.",
        "price": Decimal("1499"),
        "category": "صوتيات",
        "stock": 12,
    },
    {
        "name": "ساعة ذكية",
        "emoji": "⌚",
        "description": "شاشة ملونة، قياس نبض القلب والنوم، وإشعارات المكالمات والرسائل.",
        "price": Decimal("2899"),
        "category": "أجهزة قابلة للارتداء",
        "stock": 8,
    },
    {
        "name": "لوحة مفاتيح ميكانيكية",
        "emoji": "⌨️",
        "description": "مفاتيح ميكانيكية سريعة الاستجابة وإضاءة خلفية قابلة للتعديل.",
        "price": Decimal("1750"),
        "category": "ملحقات كمبيوتر",
        "stock": 15,
    },
    {
        "name": "ماوس لاسلكي",
        "emoji": "🖱️",
        "description": "ماوس خفيف ومريح لليد، اتصال لاسلكي ثابت وبطارية طويلة العمر.",
        "price": Decimal("649"),
        "category": "ملحقات كمبيوتر",
        "stock": 25,
    },
    {
        "name": "باور بانك 10000mAh",
        "emoji": "🔋",
        "description": "بطارية متنقلة بسعة 10000 مللي أمبير وشحن سريع لمنفذين.",
        "price": Decimal("899"),
        "category": "طاقة",
        "stock": 20,
    },
    {
        "name": "مكبر صوت بلوتوث",
        "emoji": "🔊",
        "description": "صوت قوي وواضح بحجم صغير، مناسب للبيت والرحلات.",
        "price": Decimal("1199"),
        "category": "صوتيات",
        "stock": 10,
    },
]


class Command(BaseCommand):
    help = "يزرع 6 منتجات تجريبية (لا يكررها لو شغّلته تاني)"

    def handle(self, *args, **options):
        created_count = 0
        for data in PRODUCTS:
            # البحث بالاسم: لو موجود نتركه كما هو (لا نصفّر مخزونه مثلًا)
            _product, created = Product.objects.get_or_create(
                name=data["name"], defaults=data
            )
            created_count += int(created)
        self.stdout.write(
            self.style.SUCCESS(
                f"تم: أُنشئ {created_count} منتجًا جديدًا "
                f"(الإجمالي الآن {Product.objects.count()})."
            )
        )
