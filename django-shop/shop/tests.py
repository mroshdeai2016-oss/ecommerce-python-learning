"""
اختبارات دخان (smoke tests) بسيطة: تتأكد إن الأساسيات شغالة.
تشغيلها:  python manage.py test
Django بيعمل قاعدة بيانات مؤقتة للاختبار ويمسحها بعد ما يخلص،
فبياناتك الحقيقية لا تتأثر.
"""
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Order, Product


class ShopSmokeTests(TestCase):
    def setUp(self):
        # setUp بتشتغل قبل كل اختبار: نجهّز منتجًا واحدًا
        self.product = Product.objects.create(
            name="سماعات لاسلكية",
            emoji="🎧",
            description="سماعات تجريبية للاختبار",
            price=Decimal("1499"),
            category="صوتيات",
            stock=12,
        )

    def test_home_page_loads_and_shows_product(self):
        response = self.client.get(reverse("product_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "سماعات لاسلكية")

    def test_add_to_cart(self):
        response = self.client.post(reverse("cart_add", args=[self.product.id]))
        # بعد POST ناجح نتوقع redirect (302) — نمط Post/Redirect/Get
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session["cart"], {str(self.product.id): 1})

    def test_checkout_creates_order_and_decrements_stock(self):
        self.client.post(reverse("cart_add", args=[self.product.id]))
        response = self.client.post(
            reverse("checkout"),
            {
                "customer_name": "محمد أحمد",
                "phone": "01000000000",
                "address": "القاهرة، شارع التحرير",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.count(), 1)

        order = Order.objects.get()
        self.assertEqual(order.total, Decimal("1499.00"))
        self.assertEqual(order.items.get().price_at_purchase, Decimal("1499.00"))

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 11)  # 12 - 1
        self.assertEqual(self.client.session["cart"], {})  # السلة اتفرّغت
