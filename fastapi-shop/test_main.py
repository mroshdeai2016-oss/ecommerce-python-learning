"""
اختبارات دخان (smoke tests) سريعة لمتجر FastAPI.

الفكرة: نتأكد إن أهم المسارات شغالة من غير ما نفتح متصفح:
الصفحة الرئيسية، الـ API، وإنشاء طلب من الـ API ومن السلة.

التشغيل (بعد تثبيت requirements-dev.txt):
    pytest -q

ملحوظة مهمة: بنضبط متغير البيئة SHOP_DB على ملف مؤقت *قبل* استيراد main،
عشان الاختبارات ما تلمسش قاعدة بيانات المتجر الحقيقية (shop.db).
وكمان بنشيل DATABASE_URL لو كان مضبوط في البيئة، عشان الاختبارات
تشتغل دايمًا على SQLite المؤقتة دي ومش على PostgreSQL حقيقية بالغلط.
"""

import os
import tempfile

# --- قاعدة بيانات مؤقتة للاختبارات فقط (SQLite دايمًا) ---
os.environ.pop("DATABASE_URL", None)
_tmpdir = tempfile.mkdtemp(prefix="fastapi-shop-test-")
os.environ["SHOP_DB"] = os.path.join(_tmpdir, "test-shop.db")

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402

client = TestClient(app)


def test_home_page_loads_with_products():
    """الصفحة الرئيسية ترجع 200 وفيها منتج معروف."""
    response = client.get("/")
    assert response.status_code == 200
    assert "سماعات لاسلكية" in response.text


def test_api_products_returns_six_seeded_products():
    """الـ API يرجع المنتجات الستة المزروعة تلقائيًا."""
    response = client.get("/api/products")
    assert response.status_code == 200
    products = response.json()
    assert len(products) == 6
    assert products[0]["name"] == "سماعات لاسلكية"
    assert products[0]["price"] == 1499


def test_api_products_search_and_category_filter():
    """البحث q وفلتر category شغالين في الـ API."""
    response = client.get("/api/products", params={"category": "صوتيات"})
    assert response.status_code == 200
    assert len(response.json()) == 2

    response = client.get("/api/products", params={"q": "ماوس"})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "ماوس لاسلكي"


def test_api_product_not_found_returns_404():
    """منتج غير موجود = 404."""
    response = client.get("/api/products/9999")
    assert response.status_code == 404


def test_api_create_order_decrements_stock():
    """إنشاء طلب من الـ API يرجع order_id وtotal وينقّص المخزون."""
    before = client.get("/api/products/4").json()  # الماوس: 649 جنيه

    response = client.post(
        "/api/orders",
        json={
            "customer_name": "محمد",
            "phone": "01000000000",
            "address": "القاهرة",
            "items": [{"product_id": 4, "quantity": 2}],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["order_id"] >= 1
    assert data["total"] == 649 * 2

    after = client.get("/api/products/4").json()
    assert after["stock"] == before["stock"] - 2


def test_api_create_order_insufficient_stock_returns_400():
    """طلب كمية أكبر من المخزون = 400."""
    response = client.post(
        "/api/orders",
        json={
            "customer_name": "محمد",
            "phone": "01000000000",
            "address": "القاهرة",
            "items": [{"product_id": 2, "quantity": 999}],
        },
    )
    assert response.status_code == 400


def test_cart_and_checkout_flow():
    """رحلة كاملة: إضافة للسلة (cookie) ثم checkout ثم صفحة النجاح."""
    # عميل جديد بسلة نظيفة (كوكيز منفصلة عن باقي الاختبارات)
    shopper = TestClient(app)

    # الإضافة بتحوّل لصفحة السلة، والـ TestClient بيتبع التحويل وبيحفظ الـ cookie
    response = shopper.post("/cart/add/1", data={"quantity": 1})
    assert response.status_code == 200
    assert "سماعات لاسلكية" in response.text  # ظهرت في صفحة السلة

    response = shopper.post(
        "/checkout",
        data={
            "customer_name": "محمد",
            "phone": "01000000000",
            "address": "القاهرة",
        },
    )
    assert response.status_code == 200
    assert "تم استلام طلبك بنجاح" in response.text

    # بعد الشراء السلة لازم تبقى فارغة
    response = shopper.get("/cart")
    assert "سلتك فارغة" in response.text
