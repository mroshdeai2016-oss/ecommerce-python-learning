"""
اختبارات سريعة (smoke tests) لمتجر Flask.

الفكرة: نستخدم app.test_client() لمحاكاة متصفح بدون تشغيل سيرفر،
ونوجّه التطبيق لقاعدة بيانات مؤقتة حتى لا نلمس shop.db الحقيقية.

التشغيل (بعد تثبيت Flask):
    python -m unittest test_app -v
    # أو لو عندك pytest:
    pytest test_app.py -v
"""

import os
import sqlite3
import tempfile
import unittest

from app import app, init_db


class ShopTestCase(unittest.TestCase):
    def setUp(self):
        # قاعدة بيانات مؤقتة جديدة لكل اختبار -> المنتجات تُزرع من الصفر
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        app.config["TESTING"] = True
        app.config["DATABASE"] = self.db_path
        # الاختبارات دائمًا على SQLite المؤقتة، حتى لو كانت الطرفية
        # التي شغّلت الاختبارات فيها DATABASE_URL مضبوطًا لـ PostgreSQL:
        # نصفره هنا صراحة حتى لا تلمس الاختبارات قاعدة حقيقية أبدًا.
        app.config["DATABASE_URL"] = None
        init_db()
        self.client = app.test_client()

    def tearDown(self):
        try:
            os.unlink(self.db_path)
        except OSError:
            pass  # على ويندوز قد يكون الملف مقفلًا لحظة الحذف، لا مشكلة

    # ---------- مساعدات ----------
    def get_text(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)

    def stock_of(self, product_id):
        conn = sqlite3.connect(self.db_path)
        try:
            return conn.execute(
                "SELECT stock FROM products WHERE id = ?", (product_id,)
            ).fetchone()[0]
        finally:
            conn.close()

    # ---------- الاختبارات ----------
    def test_home_lists_seeded_products(self):
        html = self.get_text("/")
        self.assertIn("سماعات لاسلكية", html)
        self.assertIn("باور بانك 10000mAh", html)
        self.assertIn("1,499", html)  # سعر السماعات منسقًا

    def test_search_and_category_filter(self):
        html = self.get_text("/?q=ماوس")
        self.assertIn("ماوس لاسلكي", html)
        self.assertNotIn("ساعة ذكية", html)

        html = self.get_text("/?category=صوتيات")
        self.assertIn("سماعات لاسلكية", html)
        self.assertIn("مكبر صوت بلوتوث", html)
        self.assertNotIn("ماوس لاسلكي", html)

    def test_product_detail_and_404(self):
        html = self.get_text("/product/1")
        self.assertIn("سماعات لاسلكية", html)
        self.assertIn("المخزون: 12", html)
        self.assertEqual(self.client.get("/product/999").status_code, 404)

    def test_add_to_cart_and_total(self):
        response = self.client.post("/cart/add/4", data={"qty": "2"})
        self.assertEqual(response.status_code, 302)  # إعادة توجيه للسلة

        html = self.get_text("/cart")
        self.assertIn("ماوس لاسلكي", html)
        self.assertIn("1,298", html)  # 649 × 2

        with self.client.session_transaction() as sess:
            self.assertEqual(sess["cart"], {"4": 2})

    def test_cannot_add_more_than_stock(self):
        # مخزون الساعة الذكية 8، نحاول إضافة 99
        response = self.client.post(
            "/cart/add/2", data={"qty": "99"}, follow_redirects=True
        )
        html = response.get_data(as_text=True)
        self.assertIn("المتوفر", html)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("cart", {}), {})

    def test_update_and_remove_cart_item(self):
        self.client.post("/cart/add/4", data={"qty": "1"})

        self.client.post("/cart/update/4", data={"qty": "3"})
        html = self.get_text("/cart")
        self.assertIn("1,947", html)  # 649 × 3

        # qty = 0 يعني الحذف
        self.client.post("/cart/update/4", data={"qty": "0"})
        html = self.get_text("/cart")
        self.assertIn("سلتك فارغة", html)

        # والحذف الصريح يعمل أيضًا
        self.client.post("/cart/add/4", data={"qty": "1"})
        self.client.post("/cart/remove/4")
        html = self.get_text("/cart")
        self.assertIn("سلتك فارغة", html)

    def test_checkout_creates_order_and_decrements_stock(self):
        self.assertEqual(self.stock_of(1), 12)
        self.client.post("/cart/add/1", data={"qty": "2"})

        html = self.get_text("/checkout")
        self.assertIn("ملخص الطلب", html)

        response = self.client.post(
            "/checkout",
            data={
                "name": "محمد تجريبي",
                "phone": "01000000000",
                "address": "القاهرة، مصر",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/success/1", response.headers["Location"])

        html = self.get_text("/success/1")
        self.assertIn("رقم الطلب: 1", html)
        self.assertIn("2,998", html)  # 1499 × 2

        # المخزون نقص، والسلة فرغت
        self.assertEqual(self.stock_of(1), 10)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("cart", {}), {})

    def test_checkout_with_empty_cart_redirects_home(self):
        response = self.client.get("/checkout")
        self.assertEqual(response.status_code, 302)


if __name__ == "__main__":
    unittest.main()
