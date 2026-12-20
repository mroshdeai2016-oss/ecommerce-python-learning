"""
متجر إلكتروني صغير بـ FastAPI — نسخة تعليمية بالعربي
=====================================================

الهدف من الملف ده: تشوف نفس المتجر اللي اتعمل بـ Django و Flask،
بس المرة دي بـ FastAPI، وتفهم إيه اللي بيخلي FastAPI ممتاز في الـ APIs.

الملف متقسم لأجزاء، كل جزء عليه تعليق بالعربي:
  1) الاستيرادات والإعدادات
  2) قاعدة البيانات: SQLite افتراضيًا، أو PostgreSQL لو ضبطت DATABASE_URL
     (SQL يدوي من غير ORM، وطبقة صغيرة بتوحّد الفرق بين القاعدتين)
  3) زرع المنتجات التجريبية
  4) السلة (cookie + قاموس في الذاكرة — للتعلم فقط!)
  5) نماذج Pydantic الخاصة بالـ API
  6) مسارات صفحات HTML (Jinja2Templates)
  7) مسارات الـ API اللي بترجع JSON

التشغيل:  uvicorn main:app --reload
وبعدين افتح:
  http://127.0.0.1:8000        -> المتجر (HTML)
  http://127.0.0.1:8000/docs   -> توثيق الـ API التلقائي (جرّبه بنفسك!)
"""

# ============================================================
# 1) الاستيرادات والإعدادات
# ============================================================
import os
import sqlite3
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

# مجلد المشروع (المجلد اللي فيه الملف ده)
BASE_DIR = Path(__file__).resolve().parent

# اختيار قاعدة البيانات بمتغيرات البيئة:
# - DATABASE_URL بصيغة postgresql://user:pass@host:5432/dbname
#   -> نشتغل على PostgreSQL (سيرفر قاعدة بيانات حقيقي منفصل)
# - من غير DATABASE_URL -> SQLite في ملف، افتراضيًا shop.db جنب main.py،
#   ونقدر نغيّر مساره بمتغير SHOP_DB (مفيد في الاختبارات لقاعدة مؤقتة)
# جرّب بنفسك: شغّل مرة من غير DATABASE_URL ومرة بيه، ولاحظ إن
# المتجر والـ API و/docs ما اتغيروش — اللي اتبدّل طبقة البيانات بس (جزء 2).
DATABASE_URL = os.environ.get("DATABASE_URL", "")
USE_POSTGRES = DATABASE_URL.startswith(("postgresql://", "postgres://"))
DB_PATH = os.environ.get("SHOP_DB", str(BASE_DIR / "shop.db"))

# إنشاء تطبيق FastAPI
# العنوان والوصف دول بيظهروا في صفحة /docs التلقائية
app = FastAPI(
    title="متجر FastAPI التعليمي",
    description="متجر إلكتروني صغير: صفحات HTML + API JSON في نفس التطبيق",
    version="1.0.0",
)

# محرك القوالب Jinja2: بيقرأ ملفات HTML من مجلد templates
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


# ============================================================
# 2) قاعدة البيانات: SQLite أو PostgreSQL (طبقة موحّدة صغيرة)
# ============================================================
# المتجر بيشتغل على قاعدتين، والاختيار بمتغير بيئة واحد:
#   - من غير DATABASE_URL  -> SQLite في ملف shop.db (الافتراضي، للتعلم والتجربة)
#   - DATABASE_URL=postgresql://user:pass@localhost:5432/dbname -> PostgreSQL
#
# الفكرة التعليمية هنا: مسارات HTML والـ API (أجزاء 6 و 7) ما تعرفش
# أصلًا أي قاعدة شغالة تحتها. كل اللي يعرف الفرق هو الجزء ده بس:
# طبقة صغيرة فيها db_connection() والدوال المساعدة تحتها، وباقي الكود
# بيكتب SQL مرة واحدة بصيغة SQLite، والطبقة دي بتترجم الفروق.
#
# الفروق اللي الطبقة دي بتخفيها عن باقي الكود:
#   أ) علامة مكان القيمة: SQLite بتستخدم "؟" يعني "?"،
#      وPostgreSQL (مكتبة psycopg) بتستخدم "%s" — بنحوّل تلقائيًا.
#   ب) شكل الصف الراجع: sqlite3.Row مقابل dict جاهز من dict_row
#      في psycopg — في الحالتين بنوصل للأعمدة بالاسم row["name"].
#   ج) تعريف عمود الـ id التلقائي في CREATE TABLE:
#      AUTOINCREMENT في SQLite مقابل SERIAL في PostgreSQL.
#   د) معرفة id الصف اللي لسه مدخّلينه: cursor.lastrowid في SQLite،
#      مقابل إضافة RETURNING id لآخر جملة INSERT في PostgreSQL.
#   هـ) إدارة الاتصال بـ with: في sqlite3 جملة
#      "with get_connection() as conn" بتعمل commit/rollback بس
#      ومش بتقفل الاتصال، بينما في psycopg الـ with بيقفل الاتصال
#      كمان. عشان السلوك يبقى واحد ومضمون في الحالتين، عملنا
#      contextmanager خاص بينا (db_connection) بيضمن دايمًا:
#      commit عند النجاح، rollback عند أي خطأ، وإغلاق في كل الأحوال.

from contextlib import contextmanager


def _open_raw_connection():
    """يفتح الاتصال الخام بالمكتبة المناسبة ويرجّعه (من غير أي توحيد)."""
    if USE_POSTGRES:
        # استيراد psycopg هنا جوّه الدالة مش فوق الملف قصدًا:
        # اللي بيجرّب SQLite بس مش محتاج يثبّت psycopg أصلًا،
        # والاختبارات بتشتغل على SQLite من غير الحزمة دي.
        import psycopg
        from psycopg.rows import dict_row

        # dict_row: كل صف يرجع dict جاهز {"id": 1, "name": ...}
        # وهو المقابل لــ row_factory = sqlite3.Row تحت.
        return psycopg.connect(DATABASE_URL, row_factory=dict_row)

    conn = sqlite3.connect(DB_PATH)
    # row_factory بيخلينا نوصل للأعمدة بالاسم: row["name"] بدل row[1]
    conn.row_factory = sqlite3.Row
    return conn


class _Connection:
    """
    غلاف صغير حوالين الاتصال الخام بيقدّم واجهة واحدة للقاعدتين.

    باقي الكود بيكتب SQL دايمًا بعلامات "?" (صيغة SQLite)،
    والغلاف ده بيحوّلها لـ "%s" لو القاعدة PostgreSQL.
    """

    def __init__(self, raw):
        self._raw = raw

    def _translate(self, sql: str) -> str:
        # تحويل علامات مكان القيم: ? (SQLite) -> %s (PostgreSQL)
        # ملحوظة: التحويل البسيط ده كافي لأن جمل الـ SQL عندنا
        # مفيهاش علامة % حرفية؛ لو كان فيها كنا هنحتاج نكتبها %% في psycopg.
        if USE_POSTGRES:
            return sql.replace("?", "%s")
        return sql

    def execute(self, sql: str, params=()):
        """ينفّذ جملة SQL واحدة ويرجع الـ cursor (عليه fetchone/fetchall)."""
        return self._raw.execute(self._translate(sql), params)

    def executemany(self, sql: str, seq_of_params):
        """ينفّذ نفس الجملة على صفوف كتير (بنستخدمها في زرع المنتجات)."""
        # sqlite3 عندها executemany على الاتصال نفسه، وpsycopg على الـ cursor —
        # فبنستخدم الـ cursor في الحالتين عشان الواجهة تبقى واحدة.
        cursor = self._raw.cursor()
        cursor.executemany(self._translate(sql), seq_of_params)
        return cursor

    def insert_returning_id(self, sql: str, params=()) -> int:
        """
        ينفّذ INSERT ويرجع id الصف الجديد — ودي من أوضح الفروق:
          - SQLite: بعد التنفيذ، cursor.lastrowid فيه الـ id.
          - PostgreSQL: مفيش lastrowid؛ بنضيف RETURNING id لآخر
            الجملة فترجع الـ id كأنه نتيجة SELECT، ونقرأه بـ fetchone.
        الجملة اللي بتوصل هنا من غير RETURNING، واحنا بنضيفها عند الحاجة.
        """
        if USE_POSTGRES:
            cursor = self.execute(sql + " RETURNING id", params)
            return cursor.fetchone()["id"]
        cursor = self.execute(sql, params)
        return cursor.lastrowid


@contextmanager
def db_connection():
    """
    الاستخدام:  with db_connection() as conn:  ... شغل SQL ...

    بيضمن نفس السلوك على القاعدتين:
      - نجاح: commit في الآخر
      - أي استثناء (حتى HTTPException بتاع "المخزون مش كافي"): rollback
      - وفي كل الأحوال: إغلاق الاتصال

    ليه ما استخدمناش with بتاعة المكتبة نفسها؟ لأن معناها مختلف:
    sqlite3 الـ with بتاعها commit/rollback فقط ولا تقفل،
    وpsycopg الـ with بتاعها يقفل الاتصال كمان. التوحيد هنا بيمنع
    تسريب اتصالات مفتوحة في حالة، وأخطاء غامضة في التانية.
    """
    raw = _open_raw_connection()
    try:
        yield _Connection(raw)
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()


def init_db() -> None:
    """ينشئ الجداول لو مش موجودة، ويزرع المنتجات لو الجدول فارغ."""
    # فرق CREATE TABLE بين القاعدتين:
    #   - عمود id تلقائي: INTEGER PRIMARY KEY AUTOINCREMENT (SQLite)
    #     مقابل SERIAL PRIMARY KEY (PostgreSQL)
    #   - قيمة created_at الافتراضية: datetime('now','localtime') (SQLite)
    #     مقابل to_char(now(), ...) (PostgreSQL) — وخلّينا النوع TEXT
    #     في الحالتين عشان شكل البيانات الراجعة يبقى واحد.
    if USE_POSTGRES:
        id_column = "SERIAL PRIMARY KEY"
        created_default = "to_char(now(), 'YYYY-MM-DD HH24:MI:SS')"
    else:
        id_column = "INTEGER PRIMARY KEY AUTOINCREMENT"
        created_default = "datetime('now', 'localtime')"

    statements = [
        f"""
        CREATE TABLE IF NOT EXISTS products (
            id          {id_column},
            name        TEXT    NOT NULL,
            emoji       TEXT    NOT NULL,
            description TEXT    NOT NULL,
            category    TEXT    NOT NULL,
            price       INTEGER NOT NULL,
            stock       INTEGER NOT NULL
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS orders (
            id            {id_column},
            customer_name TEXT    NOT NULL,
            phone         TEXT    NOT NULL,
            address       TEXT    NOT NULL,
            total         INTEGER NOT NULL,
            created_at    TEXT    NOT NULL DEFAULT ({created_default})
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS order_items (
            id         {id_column},
            order_id   INTEGER NOT NULL REFERENCES orders(id),
            product_id INTEGER NOT NULL REFERENCES products(id),
            quantity   INTEGER NOT NULL,
            price      INTEGER NOT NULL
        )
        """,
    ]

    with db_connection() as conn:
        for statement in statements:
            conn.execute(statement)

        # زرع المنتجات التجريبية: بس لو جدول المنتجات فارغ تمامًا
        # (لاحظ AS n: مع dict_row الصف قاموس، فبنقرأ row["n"] بالاسم
        #  بدل row[0] — وده بيشتغل على sqlite3.Row كمان)
        count = conn.execute("SELECT COUNT(*) AS n FROM products").fetchone()["n"]
        if count == 0:
            conn.executemany(
                "INSERT INTO products (name, emoji, description, category, price, stock)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                SEED_PRODUCTS,
            )
        # مفيش conn.commit() هنا: الـ with بتاعة db_connection بتعمله عند النجاح


# ============================================================
# 3) المنتجات التجريبية (نفس منتجات نسختي Django و Flask بالضبط)
# ============================================================
# كل منتج: (الاسم، emoji، الوصف، التصنيف، السعر بالجنيه، المخزون)
SEED_PRODUCTS = [
    ("سماعات لاسلكية", "🎧", "سماعات بلوتوث بخاصية إلغاء الضوضاء وبطارية تدوم 30 ساعة.", "صوتيات", 1499, 12),
    ("ساعة ذكية", "⌚", "ساعة ذكية بشاشة أموليد وتتبع للنبض والنوم والرياضة.", "أجهزة قابلة للارتداء", 2899, 8),
    ("لوحة مفاتيح ميكانيكية", "⌨️", "لوحة مفاتيح ميكانيكية بإضاءة RGB ومفاتيح هادئة للكتابة الطويلة.", "ملحقات كمبيوتر", 1750, 15),
    ("ماوس لاسلكي", "🖱️", "ماوس لاسلكي خفيف ودقيق، بطارية تدوم حتى 12 شهرًا.", "ملحقات كمبيوتر", 649, 25),
    ("باور بانك 10000mAh", "🔋", "باور بانك بسعة 10000 مللي أمبير وشحن سريع 22.5 واط.", "طاقة", 899, 20),
    ("مكبر صوت بلوتوث", "🔊", "مكبر صوت بلوتوث محمول بصوت قوي ومقاومة لرذاذ الماء.", "صوتيات", 1199, 10),
]

# تشغيل إنشاء الجداول والزرع مرة واحدة عند استيراد الملف
# (يعني أول ما السيرفر يشتغل، أو أول ما الاختبارات تستورد التطبيق)
init_db()


# --- دوال مساعدة للقراءة والكتابة في قاعدة البيانات ---
# الدوال دي هي "طبقة البيانات" اللي مسارات HTML والـ API بيكلموها.
# لاحظ إن مفيش فيها أي ذكر لـ SQLite أو PostgreSQL: كلها بتستخدم
# db_connection() وبنكتب SQL بعلامات "?"، والترجمة بتحصل تحتها.


def fetch_products(q: str = "", category: str = "") -> list[dict]:
    """يرجع المنتجات، مع بحث اختياري بالاسم وفلتر اختياري بالتصنيف."""
    sql = "SELECT * FROM products WHERE 1=1"
    params: list = []
    if q:
        # LIKE في القاعدتين حساسة/غير حساسة لحالة الحروف بشكل مختلف شوية،
        # لكن مع أسماء عربية البحث الجزئي بيشتغل زي ما هو في الحالتين.
        sql += " AND name LIKE ?"
        params.append(f"%{q}%")
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY id"

    with db_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        # dict(row): في SQLite بيحوّل sqlite3.Row لقاموس،
        # وفي PostgreSQL الصف قاموس أصلًا (dict_row) فهي مجرد نسخة منه.
        return [dict(row) for row in rows]


def fetch_product(product_id: int) -> Optional[dict]:
    """يرجع منتجًا واحدًا بالـ id، أو None لو مش موجود."""
    with db_connection() as conn:
        row = conn.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        return dict(row) if row else None


def fetch_categories() -> list[str]:
    """يرجع قائمة التصنيفات الموجودة فعلًا في المنتجات (من غير تكرار)."""
    with db_connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT category FROM products ORDER BY category"
        ).fetchall()
        return [row["category"] for row in rows]


def create_order(customer_name: str, phone: str, address: str,
                 items: list[tuple[int, int]]) -> tuple[int, int]:
    """
    ينشئ طلبًا من قائمة [(product_id, quantity), ...] وينقّص المخزون.

    الدالة دي مشتركة بين صفحة الـ checkout (HTML) ومسار POST /api/orders (JSON)،
    عشان منطق إنشاء الطلب يبقى مكتوب مرة واحدة بس.
    وهي كمان مشتركة بين SQLite وPostgreSQL من غير أي تعديل.

    بترجع (order_id, total).
    وبترفع HTTPException لو منتج مش موجود (404) أو المخزون مش كافي (400).
    """
    # كل الشغل جوّه with واحدة = معاملة (transaction) واحدة:
    # لو أي خطوة فشلت (حتى رفع HTTPException تحت)، db_connection
    # بيعمل rollback فمفيش طلب نص مكتوب ولا مخزون منقوص بالغلط.
    with db_connection() as conn:
        # أولًا: نتأكد من كل المنتجات والمخزون قبل ما نكتب أي حاجة
        lines = []  # (product_dict, quantity)
        total = 0
        for product_id, quantity in items:
            row = conn.execute(
                "SELECT * FROM products WHERE id = ?", (product_id,)
            ).fetchone()
            if row is None:
                raise HTTPException(status_code=404,
                                    detail=f"المنتج رقم {product_id} غير موجود")
            if quantity > row["stock"]:
                raise HTTPException(
                    status_code=400,
                    detail=f"المخزون غير كافٍ لمنتج «{row['name']}»: "
                           f"المتاح {row['stock']} والمطلوب {quantity}",
                )
            lines.append((dict(row), quantity))
            total += row["price"] * quantity

        # ثانيًا: نكتب الطلب وبنوده وننقّص المخزون
        # insert_returning_id بيخفي فرق lastrowid (SQLite)
        # مقابل RETURNING id (PostgreSQL) — شوف تعريفها في جزء 2.
        order_id = conn.insert_returning_id(
            "INSERT INTO orders (customer_name, phone, address, total) VALUES (?, ?, ?, ?)",
            (customer_name, phone, address, total),
        )
        for product, quantity in lines:
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price)"
                " VALUES (?, ?, ?, ?)",
                (order_id, product["id"], quantity, product["price"]),
            )
            conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (quantity, product["id"]),
            )
        # مفيش conn.commit() هنا: الخروج الناجح من الـ with بيعمله
        return order_id, total


def fetch_order(order_id: int) -> Optional[dict]:
    """يرجع الطلب وبنوده (مع اسم المنتج وemoji) أو None لو مش موجود."""
    with db_connection() as conn:
        row = conn.execute(
            "SELECT * FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        if row is None:
            return None
        order = dict(row)
        item_rows = conn.execute(
            """
            SELECT order_items.quantity, order_items.price,
                   products.name, products.emoji
            FROM order_items
            JOIN products ON products.id = order_items.product_id
            WHERE order_items.order_id = ?
            """,
            (order_id,),
        ).fetchall()
        order["items"] = [dict(r) for r in item_rows]
        return order


# ============================================================
# 4) السلة: cookie + قاموس في الذاكرة
# ============================================================
# ⚠️ تنبيه تعليمي مهم:
# السلة هنا محفوظة في قاموس (dict) في ذاكرة السيرفر، والمتصفح بيحمل
# cookie فيه cart_id عشوائي بيربطه بسَلّته.
# ده بسيط ومناسب للتعلم، لكنه:
#   - بيضيع أول ما السيرفر يعيد التشغيل (الذاكرة بتتمسح)
#   - مش بيشتغل لو عندك أكتر من نسخة سيرفر شغالة
# في الإنتاج الحقيقي بنحفظ السلة في session على السيرفر أو في قاعدة
# البيانات نفسها (جدول carts + cart_items)، أو في Redis.
#
# شكل القاموس: {cart_id: {str(product_id): quantity}}
# (مفتاح المنتج نص str مش int، زي ما بيحصل عادة مع JSON/الكوكيز)
carts: dict[str, dict[str, int]] = {}


def get_cart(request: Request) -> dict[str, int]:
    """يرجع سلة الزائر الحالي من الـ cookie، أو سلة فارغة لو مفيش."""
    cart_id = request.cookies.get("cart_id")
    if cart_id and cart_id in carts:
        return carts[cart_id]
    return {}


def cart_count(request: Request) -> int:
    """عدد القطع الكلي في السلة (عشان يظهر في شريط التنقل)."""
    return sum(get_cart(request).values())


def cart_lines(request: Request) -> tuple[list[dict], int]:
    """
    يحوّل السلة الخام {product_id: qty} لقائمة جاهزة للعرض:
    كل سطر فيه بيانات المنتج والكمية والمجموع الفرعي، ومعاهم الإجمالي.
    """
    lines = []
    total = 0
    for product_id_str, quantity in get_cart(request).items():
        product = fetch_product(int(product_id_str))
        if product is None:
            continue  # منتج اتحذف من القاعدة؟ نتجاهله بهدوء
        subtotal = product["price"] * quantity
        total += subtotal
        lines.append({
            "product": product,
            "quantity": quantity,
            "subtotal": subtotal,
        })
    return lines, total


# ============================================================
# 5) نماذج Pydantic الخاصة بالـ API
# ============================================================
# دي من أقوى مميزات FastAPI: بتعرّف شكل البيانات بـ class عادي
# مع type hints، وFastAPI + Pydantic بيعملوا الباقي:
#   - التحقق من الأنواع والقيم تلقائيًا (طلب غلط = رد 422 واضح)
#   - توثيق تلقائي في /docs تقدر تجرب منه بنفسك
#   - تحويل JSON لقاموس/كائنات بايثون من غير ما تكتب أي كود تحويل


class ProductOut(BaseModel):
    """شكل المنتج زي ما بيرجع في ردود الـ API (JSON)."""
    id: int
    name: str
    emoji: str
    description: str
    category: str
    price: int   # بالجنيه
    stock: int


class OrderItemIn(BaseModel):
    """بند واحد داخل طلب الـ API: منتج + كمية."""
    product_id: int
    # gt=0 معناها: الكمية لازم تكون أكبر من صفر، وإلا Pydantic يرفض الطلب
    quantity: int = Field(gt=0, description="الكمية المطلوبة (أكبر من صفر)")


class OrderIn(BaseModel):
    """جسم طلب POST /api/orders كله."""
    customer_name: str = Field(min_length=1, description="اسم العميل")
    phone: str = Field(min_length=1, description="رقم الهاتف")
    address: str = Field(min_length=1, description="عنوان التوصيل")
    items: list[OrderItemIn] = Field(min_length=1, description="بنود الطلب")


class OrderOut(BaseModel):
    """الرد بعد إنشاء طلب ناجح من الـ API."""
    order_id: int
    total: int  # الإجمالي بالجنيه


# ============================================================
# 6) مسارات صفحات HTML (نفس مسارات نسختي Django و Flask)
# ============================================================
# لاحظ: المسارات دي بترجع صفحات HTML جاهزة للمتصفح (response_class=HTMLResponse)،
# وبتقرأ بيانات الفورمات بـ Form(...) — وده سبب احتياجنا لحزمة python-multipart.


@app.get("/", response_class=HTMLResponse)
def home(request: Request, q: str = "", category: str = ""):
    """
    الصفحة الرئيسية: شبكة المنتجات.
    q و category بييجوا من رابط الصفحة (?q=...&category=...) —
    FastAPI بيقرأهم تلقائيًا لأنهم parameters في الدالة.
    """
    products = fetch_products(q=q, category=category)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "products": products,
            "categories": fetch_categories(),
            "q": q,
            "category": category,
            "cart_count": cart_count(request),
        },
    )


@app.get("/product/{product_id}", response_class=HTMLResponse)
def product_detail(request: Request, product_id: int):
    """صفحة منتج واحد. الـ {product_id} في المسار بيتحول لـ int تلقائيًا."""
    product = fetch_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="المنتج غير موجود")
    return templates.TemplateResponse(
        request,
        "product.html",
        {"product": product, "cart_count": cart_count(request)},
    )


@app.post("/cart/add/{product_id}")
def cart_add(request: Request, product_id: int, quantity: int = Form(1)):
    """يضيف منتجًا للسلة (أو يزوّد كميته) وبعدين يحوّل لصفحة السلة."""
    product = fetch_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="المنتج غير موجود")

    # لو الزائر لسه معندوش cart_id في الـ cookie، نولّد واحد جديد
    cart_id = request.cookies.get("cart_id")
    is_new_cart = not cart_id or cart_id not in carts
    if is_new_cart:
        cart_id = str(uuid.uuid4())
        carts[cart_id] = {}

    cart = carts[cart_id]
    key = str(product_id)
    # الكمية الجديدة لا تتجاوز المخزون المتاح
    new_quantity = min(cart.get(key, 0) + max(quantity, 1), product["stock"])
    if new_quantity > 0:
        cart[key] = new_quantity

    # التحويل بعد POST اسمه نمط Post/Redirect/Get:
    # بيمنع إعادة إرسال الفورم لو المستخدم عمل تحديث للصفحة.
    # كود 303 هو الصحيح للتحويل بعد POST.
    response = RedirectResponse(url="/cart", status_code=303)
    if is_new_cart:
        # ⚠️ نقطة مهمة: الـ cookie لازم يتحط على الـ RedirectResponse نفسه
        # اللي هنرجّعه، مش على أي response تاني — وإلا المتصفح مش هيستلمه.
        response.set_cookie(key="cart_id", value=cart_id,
                            httponly=True, samesite="lax")
    return response


@app.get("/cart", response_class=HTMLResponse)
def cart_page(request: Request):
    """صفحة السلة: البنود، الكميات، والإجمالي."""
    lines, total = cart_lines(request)
    return templates.TemplateResponse(
        request,
        "cart.html",
        {"lines": lines, "total": total, "cart_count": cart_count(request)},
    )


@app.post("/cart/remove/{product_id}")
def cart_remove(request: Request, product_id: int):
    """يحذف منتجًا من السلة تمامًا."""
    cart_id = request.cookies.get("cart_id")
    if cart_id in carts:
        carts[cart_id].pop(str(product_id), None)
    return RedirectResponse(url="/cart", status_code=303)


@app.post("/cart/update/{product_id}")
def cart_update(request: Request, product_id: int, quantity: int = Form(...)):
    """يحدّث كمية منتج في السلة. كمية صفر أو أقل = حذف المنتج."""
    cart_id = request.cookies.get("cart_id")
    if cart_id in carts:
        product = fetch_product(product_id)
        if quantity <= 0 or product is None:
            carts[cart_id].pop(str(product_id), None)
        else:
            # لا نتجاوز المخزون المتاح
            carts[cart_id][str(product_id)] = min(quantity, product["stock"])
    return RedirectResponse(url="/cart", status_code=303)


@app.get("/checkout", response_class=HTMLResponse)
def checkout_page(request: Request):
    """صفحة إتمام الشراء: ملخص السلة + فورم الاسم والهاتف والعنوان."""
    lines, total = cart_lines(request)
    if not lines:
        # سلة فارغة؟ مفيش حاجة نشتريها، نرجع لصفحة السلة
        return RedirectResponse(url="/cart", status_code=303)
    return templates.TemplateResponse(
        request,
        "checkout.html",
        {
            "lines": lines,
            "total": total,
            "cart_count": cart_count(request),
            "error": None,
            "form": {"customer_name": "", "phone": "", "address": ""},
        },
    )


@app.post("/checkout", response_class=HTMLResponse)
def checkout_submit(
    request: Request,
    customer_name: str = Form(...),
    phone: str = Form(...),
    address: str = Form(...),
):
    """
    استلام فورم إتمام الشراء:
    نتحقق من البيانات والسلة، ننشئ الطلب، ننقّص المخزون، نفرّغ السلة،
    وبعدين نحوّل لصفحة النجاح.
    """
    lines, total = cart_lines(request)

    def render_error(message: str):
        """يعيد عرض صفحة الـ checkout مع رسالة خطأ والبيانات اللي اتكتبت."""
        return templates.TemplateResponse(
            request,
            "checkout.html",
            {
                "lines": lines,
                "total": total,
                "cart_count": cart_count(request),
                "error": message,
                "form": {
                    "customer_name": customer_name,
                    "phone": phone,
                    "address": address,
                },
            },
            status_code=400,
        )

    if not lines:
        return RedirectResponse(url="/cart", status_code=303)
    if not customer_name.strip() or not phone.strip() or not address.strip():
        return render_error("من فضلك املأ الاسم والهاتف والعنوان كلهم.")

    items = [(line["product"]["id"], line["quantity"]) for line in lines]
    try:
        order_id, _total = create_order(
            customer_name.strip(), phone.strip(), address.strip(), items
        )
    except HTTPException as exc:
        # مثال: المخزون اتغير وبقى مش كافي — نعرض السبب للمستخدم
        return render_error(str(exc.detail))

    # تفريغ السلة بعد نجاح الطلب
    cart_id = request.cookies.get("cart_id")
    if cart_id in carts:
        carts[cart_id] = {}

    return RedirectResponse(url=f"/success/{order_id}", status_code=303)


@app.get("/success/{order_id}", response_class=HTMLResponse)
def success_page(request: Request, order_id: int):
    """صفحة تأكيد الطلب بعد الشراء."""
    order = fetch_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    return templates.TemplateResponse(
        request,
        "success.html",
        {"order": order, "cart_count": cart_count(request)},
    )


# ============================================================
# 7) مسارات الـ API (JSON) — هنا قوة FastAPI الحقيقية
# ============================================================
# المسارات دي مش بترجع صفحات، بترجع بيانات JSON لأي عميل:
# تطبيق موبايل، واجهة JavaScript، أو حتى سكربت بايثون تاني.
# وكلها موثقة تلقائيًا في /docs — افتحها وجرّب بنفسك من المتصفح.
#
# لاحظ استخدام response_model: FastAPI بيتحقق إن الرد مطابق للنموذج،
# وبيوثّق شكله في /docs تلقائيًا.


@app.get("/api/products", response_model=list[ProductOut], tags=["API"])
def api_list_products(q: str = "", category: str = ""):
    """قائمة المنتجات JSON، مع بحث q وفلتر category اختياريين."""
    return fetch_products(q=q, category=category)


@app.get("/api/products/{product_id}", response_model=ProductOut, tags=["API"])
def api_get_product(product_id: int):
    """منتج واحد JSON، أو 404 لو مش موجود."""
    product = fetch_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="المنتج غير موجود")
    return product


@app.post("/api/orders", response_model=OrderOut, status_code=201, tags=["API"])
def api_create_order(order: OrderIn):
    """
    إنشاء طلب من جسم JSON، مثال:

        {
          "customer_name": "محمد",
          "phone": "01000000000",
          "address": "القاهرة",
          "items": [{"product_id": 1, "quantity": 2}]
        }

    Pydantic بيتحقق من الشكل والأنواع قبل ما الدالة تشتغل أصلًا،
    واحنا بنتحقق من وجود المنتجات وكفاية المخزون جوه create_order.
    الرد: {"order_id": ..., "total": ...} بكود 201 (تم الإنشاء).
    """
    items = [(item.product_id, item.quantity) for item in order.items]
    order_id, total = create_order(
        order.customer_name, order.phone, order.address, items
    )
    return {"order_id": order_id, "total": total}
