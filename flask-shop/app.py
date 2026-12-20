"""
متجر إلكتروني صغير بـ Flask — نسخة تعليمية للمقارنة مع Django و FastAPI.

الفكرة العامة:
    Flask إطار (framework) خفيف: يعطينا التوجيه (routing) والقوالب (Jinja2)
    والجلسات (sessions) ورسائل flash، ونحن نكتب الباقي بأنفسنا.
    لذلك قاعدة البيانات هنا SQL خام بدون ORM مثل Django ORM أو SQLAlchemy
    — لترى الـ SQL بنفسك.

    قاعدة البيانات افتراضيًا SQLite (sqlite3 من المكتبة القياسية، ملف shop.db).
    وإذا ضبطت متغير البيئة DATABASE_URL بصيغة postgresql://...
    يشتغل نفس الكود على PostgreSQL عبر مكتبة psycopg (الإصدار 3).
    الفروق بين القاعدتين محصورة في طبقة صغيرة في القسم (3) أدناه،
    وباقي المسارات لا تعرف أصلًا أي قاعدة تعمل تحتها.

التشغيل:
    python app.py
    ثم افتح http://127.0.0.1:5000
    (وللتشغيل على PostgreSQL راجع قسم «التشغيل على PostgreSQL» في README)
"""

import os
import sqlite3

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

# =====================================================================
# 1) إنشاء التطبيق والإعدادات
# =====================================================================
# في Django تكون الإعدادات في ملف settings.py منفصل،
# أما في Flask فهي قاموس app.config داخل الكود نفسه (أو من متغيرات بيئة).

app = Flask(__name__)

# ⚠️ تنبيه: هذا المفتاح للتعلم المحلي فقط.
# Flask يستخدمه لتوقيع كوكي الجلسة (session) حتى لا يعبث بها المستخدم.
# في أي نشر حقيقي: ضع قيمة عشوائية طويلة في متغير بيئة ولا تكتبها في الكود.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")

# قاعدة البيانات — خياران، والاختيار بمتغير بيئة واحد:
#
# 1) الافتراضي: SQLite في ملف shop.db بجانب هذا الملف.
#    يمكن تغيير المسار بمتغير البيئة SHOP_DB
#    (الاختبارات في test_app.py تستغل ذلك لاستخدام قاعدة مؤقتة).
# 2) إذا وُجد متغير البيئة DATABASE_URL بصيغة postgresql://...
#    نستخدم PostgreSQL بدلًا من SQLite، ونتجاهل SHOP_DB تمامًا.
#    مثال: postgresql://shop:shop123@localhost:5432/flask_shop
#    (راجع ملف .env.example — لكن لاحظ أن التطبيق لا يقرأ .env بنفسه؛
#     الضبط الفعلي يكون بمتغير بيئة في الطرفية، كما في README.)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.config["DATABASE"] = os.environ.get("SHOP_DB", os.path.join(BASE_DIR, "shop.db"))
app.config["DATABASE_URL"] = os.environ.get("DATABASE_URL")


# =====================================================================
# 2) المنتجات التجريبية (تُزرع في القاعدة عند أول تشغيل إذا كانت فارغة)
# =====================================================================
# كل منتج: (الاسم, emoji, الوصف, التصنيف, السعر بالجنيه, المخزون)
SEED_PRODUCTS = [
    ("سماعات لاسلكية", "🎧", "سماعات بلوتوث بعزل ضوضاء وبطارية تدوم 30 ساعة.", "صوتيات", 1499, 12),
    ("ساعة ذكية", "⌚", "شاشة أموليد، قياس نبض القلب والنوم، ومقاومة للماء.", "أجهزة قابلة للارتداء", 2899, 8),
    ("لوحة مفاتيح ميكانيكية", "⌨️", "مفاتيح ميكانيكية سريعة وإضاءة RGB قابلة للتخصيص.", "ملحقات كمبيوتر", 1750, 15),
    ("ماوس لاسلكي", "🖱️", "ماوس خفيف صامت النقر، يعمل حتى 18 شهرًا ببطارية واحدة.", "ملحقات كمبيوتر", 649, 25),
    ("باور بانك 10000mAh", "🔋", "شحن سريع 22.5 واط ومنفذا USB لشحن جهازين معًا.", "طاقة", 899, 20),
    ("مكبر صوت بلوتوث", "🔊", "صوت قوي ببيس عميق وبطارية 12 ساعة، مناسب للرحلات.", "صوتيات", 1199, 10),
]


# =====================================================================
# 3) قاعدة البيانات (SQL خام يدويًا — لا يوجد ORM في Flask)
# =====================================================================
# في Django تكتب كلاس Model وDjango يولّد الجداول والاستعلامات،
# ويترجمها للهجة أي قاعدة تختارها في settings (SQLite أو PostgreSQL)
# دون أن يتغير كودك. هنا لا يوجد ORM، فنكتب CREATE TABLE وSELECT بأنفسنا،
# وهذا مقصود للتعلم — لكنه يعني أن فروق اللهجة بين SQLite وPostgreSQL
# مسؤوليتنا نحن. لذلك بنينا طبقة صغيرة موحّدة (هذا القسم كله) تخفي
# الفروق عن باقي الكود، فالمسارات في القسم (5) لا تعرف أي قاعدة تعمل.
#
# أهم الفروق التي تخفيها هذه الطبقة:
#   * علامة المعامل (placeholder): ‏? في SQLite مقابل %s في PostgreSQL.
#   * شكل الصف الراجع: sqlite3.Row مقابل dict_row في psycopg.
#   * تعريف المفتاح الأساسي التلقائي: AUTOINCREMENT مقابل SERIAL.
#   * الحصول على id الصف الجديد: lastrowid مقابل RETURNING id.
# وكل فرق مشروح في مكانه أدناه.

def _database_url():
    """يرجع رابط PostgreSQL إن كان مضبوطًا وصالح الشكل، وإلا None."""
    url = (app.config.get("DATABASE_URL") or "").strip()
    if url.startswith(("postgresql://", "postgres://")):
        return url
    return None


def using_postgres():
    """هل القاعدة الحالية PostgreSQL؟

    بعد فتح الاتصال نثبّت الإجابة في g حتى لا تتغير في منتصف الطلب
    لو تغيّرت الإعدادات، وقبل فتحه ننظر للإعدادات مباشرة.
    """
    if "db_is_postgres" in g:
        return g.db_is_postgres
    return _database_url() is not None


def get_db():
    """يرجع اتصال قاعدة البيانات الخاص بالطلب الحالي.

    g هو مكان Flask لتخزين بيانات تعيش مدة طلب واحد فقط،
    فنشارك اتصالًا واحدًا داخل الطلب بدل فتح اتصال جديد كل مرة.
    """
    if "db" not in g:
        url = _database_url()
        g.db_is_postgres = url is not None
        if url is not None:
            # استيراد كسول (lazy): من يشغّل SQLite فقط لا يحتاج تثبيت
            # psycopg أصلًا، ولا يدفع ثمن استيراده عند كل تشغيل.
            try:
                import psycopg
                from psycopg.rows import dict_row
            except ImportError as exc:
                raise RuntimeError(
                    "ضبطت DATABASE_URL لـ PostgreSQL لكن مكتبة psycopg "
                    "غير مثبّتة. ثبّتها بـ: pip install \"psycopg[binary]\""
                ) from exc
            # dict_row يجعل كل صف قاموسًا: row["name"] بدل row[1]
            # — وهو مقابل row_factory = sqlite3.Row في فرع SQLite أدناه.
            g.db = psycopg.connect(url, row_factory=dict_row)
        else:
            g.db = sqlite3.connect(app.config["DATABASE"])
            # row_factory يجعل كل صف يتصرف كقاموس: row["name"] بدل row[1]
            g.db.row_factory = sqlite3.Row
            # SQLite لا يفعّل فحص المفاتيح الخارجية افتراضيًا،
            # أما PostgreSQL فيفعّله دائمًا ولا يحتاج أمرًا كهذا.
            g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    """يُستدعى تلقائيًا بعد انتهاء كل طلب: نغلق الاتصال.

    لو انتهى الطلب بخطأ وكانت هناك معاملة (transaction) لم تُحسم،
    نتراجع عنها بـ rollback حتى لا يبقى نصف تعديل محفوظًا.
    هذا يعمل بنفس الطريقة في SQLite وPostgreSQL.
    (أما commit فلا يحدث هنا تلقائيًا؛ نستدعيه صراحة بعد الكتابة
    في init_db وفي checkout، حتى نرى بأنفسنا متى تُحفظ البيانات.)
    """
    db = g.pop("db", None)
    g.pop("db_is_postgres", None)
    if db is not None:
        if exception is not None:
            try:
                db.rollback()
            except Exception:
                pass  # الاتصال ربما مات أصلًا؛ الإغلاق التالي يكفي
        db.close()


# ---- دوال مساعدة موحّدة: باقي الكود يستخدمها ولا يلمس الاتصال مباشرة ----

def _adapt(sql):
    """يحوّل علامات المعاملات لصيغة القاعدة الحالية.

    نكتب كل SQL في هذا المشروع بصيغة SQLite ‏(?) لأنها الأقصر قراءة،
    وPostgreSQL (عبر psycopg) يريد %s بدلًا منها، فنحوّل هنا تلقائيًا.
    تنبيه تعليمي: التحويل الأعمى بـ replace يكفي هنا لأن SQL عندنا
    لا يحتوي علامة ? أو % حرفية داخل نص؛ في مشروع أكبر انتبه لذلك
    (في psycopg أي % حرفية في الاستعلام يجب أن تُكتب %%).
    """
    if using_postgres():
        return sql.replace("?", "%s")
    return sql


def execute(sql, params=()):
    """ينفّذ أمر كتابة (INSERT/UPDATE/...) ويرجع الـ cursor.

    لا يعمل commit — الحفظ قرار من يستدعيه، حتى تبقى عدة أوامر
    (طلب + بنوده + إنقاص المخزون) معاملة واحدة تُحفظ أو تُلغى معًا.
    """
    db = get_db()
    cursor = db.cursor()
    cursor.execute(_adapt(sql), params)
    return cursor


def query_all(sql, params=()):
    """ينفّذ SELECT ويرجع كل الصفوف كقائمة قواميس عادية.

    dict(row) توحّد الشكل: sqlite3.Row وصف dict_row من psycopg
    يتحولان معًا لقاموس بايثون عادي، فالقوالب والمسارات تتعامل
    مع product["name"] بنفس الطريقة في الحالتين.
    """
    cursor = execute(sql, params)
    return [dict(row) for row in cursor.fetchall()]


def query_one(sql, params=()):
    """مثل query_all لكن لصف واحد (أو None لو لم يوجد)."""
    cursor = execute(sql, params)
    row = cursor.fetchone()
    return dict(row) if row is not None else None


def insert_returning_id(sql, params=()):
    """ينفّذ INSERT ويرجع id الصف الجديد — وهنا فرق حقيقي بين القاعدتين:

    * SQLite: بعد الإدخال نسأل الـ cursor عن lastrowid.
    * PostgreSQL: لا يوجد lastrowid؛ نضيف RETURNING id لآخر الأمر
      فيرجع لنا id في صف نتيجة نقرأه كأي SELECT.
    (RETURNING موجود في SQLite الحديث أيضًا، لكن lastrowid هو الطريق
    الكلاسيكي هناك، والمقارنة بين الطريقتين هي الدرس نفسه.)
    """
    if using_postgres():
        cursor = execute(sql + " RETURNING id", params)
        return cursor.fetchone()["id"]
    cursor = execute(sql, params)
    return cursor.lastrowid


def init_db():
    """ينشئ الجداول إن لم تكن موجودة، ويزرع المنتجات إذا كان الجدول فارغًا."""
    # اسمح باستدعائها من خارج سياق تطبيق (مثلًا من الاختبارات أو __main__)
    if not _has_app_context():
        with app.app_context():
            init_db()
        return

    db = get_db()

    # فرق اللهجة الأوضح: المفتاح الأساسي الذي يزيد تلقائيًا.
    #   SQLite:     INTEGER PRIMARY KEY AUTOINCREMENT
    #   PostgreSQL: SERIAL PRIMARY KEY
    #               (والصيغة الأحدث في PostgreSQL هي
    #                INTEGER GENERATED ALWAYS AS IDENTITY،
    #                وSERIAL اختصار قديم لها ما زال شائعًا)
    # باقي التعريف واحد تقريبًا: TEXT وINTEGER وNOT NULL وREFERENCES
    # وDEFAULT CURRENT_TIMESTAMP تعمل في الاثنين كما هي.
    id_column = (
        "SERIAL PRIMARY KEY" if using_postgres()
        else "INTEGER PRIMARY KEY AUTOINCREMENT"
    )

    # ننفّذ كل CREATE TABLE على حدة بدل executescript،
    # لأن executescript خاصة بـ sqlite3 ولا توجد في psycopg.
    create_statements = [
        f"""
        CREATE TABLE IF NOT EXISTS products (
            id          {id_column},
            name        TEXT    NOT NULL,
            emoji       TEXT    NOT NULL,
            description TEXT    NOT NULL,
            category    TEXT    NOT NULL,
            price       INTEGER NOT NULL,   -- السعر بالجنيه (عدد صحيح للتبسيط)
            stock       INTEGER NOT NULL
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS orders (
            id            {id_column},
            customer_name TEXT    NOT NULL,
            phone         TEXT    NOT NULL,
            address       TEXT    NOT NULL,
            total         INTEGER NOT NULL,  -- إجمالي الطلب بالجنيه وقت الشراء
            created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS order_items (
            id           {id_column},
            order_id     INTEGER NOT NULL REFERENCES orders(id),
            product_id   INTEGER NOT NULL REFERENCES products(id),
            -- نحفظ نسخة من الاسم والسعر وقت الشراء،
            -- حتى لا يتغير الطلب القديم إذا تغير سعر المنتج لاحقًا.
            product_name TEXT    NOT NULL,
            unit_price   INTEGER NOT NULL,
            quantity     INTEGER NOT NULL
        )
        """,
    ]
    try:
        for statement in create_statements:
            execute(statement)

        # الزرع التلقائي يعمل في الحالتين: لو جدول المنتجات فارغ
        # (أول تشغيل على shop.db جديد، أو على قاعدة PostgreSQL جديدة)
        # نزرع المنتجات الستة. لاحظ COUNT(*) AS c حتى نقرأ النتيجة
        # بالاسم row["c"] — لأن الصف قاموس في القاعدتين، ولا يوجد
        # row[0] موحّد بين sqlite3.Row وdict_row.
        count = query_one("SELECT COUNT(*) AS c FROM products")["c"]
        if count == 0:
            # executemany موجودة على الـ cursor في المكتبتين،
            # لكن علامات المعاملات تُحوّل أولًا بـ _adapt كالمعتاد.
            cursor = db.cursor()
            cursor.executemany(
                _adapt(
                    "INSERT INTO products"
                    " (name, emoji, description, category, price, stock)"
                    " VALUES (?, ?, ?, ?, ?, ?)"
                ),
                SEED_PRODUCTS,
            )
        db.commit()
    except Exception:
        db.rollback()  # لا تترك إنشاء جداول/زرعًا نصف مكتمل
        raise


def _has_app_context():
    from flask import has_app_context

    return has_app_context()


@app.before_request
def ensure_db_ready():
    """قبل كل طلب: تأكد أن الجداول موجودة والمنتجات مزروعة.

    في مشروع حقيقي نهيّئ القاعدة مرة واحدة عند النشر (migrations)،
    لكن هنا نكرر فحصًا رخيصًا (CREATE TABLE IF NOT EXISTS) حتى يعمل
    المشروع فورًا عند أول تشغيل على أي من القاعدتين، وحتى تعمل
    الاختبارات على قاعدة SQLite مؤقتة بمجرد تغيير
    app.config["DATABASE"] وتصفير app.config["DATABASE_URL"].
    """
    init_db()


def get_product_or_404(product_id):
    """يجلب منتجًا أو يرجع صفحة 404 — مثل get_object_or_404 في Django."""
    product = query_one("SELECT * FROM products WHERE id = ?", (product_id,))
    if product is None:
        abort(404)
    return product


# =====================================================================
# 4) سلة التسوق (في الجلسة session، وليست في قاعدة البيانات)
# =====================================================================
# السلة قاموس بسيط: {"1": 2, "4": 1}  أي str(product_id) -> الكمية.
# لماذا المفتاح نص؟ لأن كوكي الجلسة يُحفظ JSON، ومفاتيح JSON نصوص دائمًا.
# في Django توجد جلسات جاهزة أيضًا، وفكرة السلة نفسها تُبنى يدويًا هناك.

def get_cart():
    """يرجع قاموس السلة الحالي من الجلسة (أو قاموسًا فارغًا)."""
    return session.get("cart", {})


def save_cart(cart):
    """يحفظ السلة في الجلسة ويعلّمها كمعدّلة حتى يرسل Flask الكوكي الجديد."""
    session["cart"] = cart
    session.modified = True


def cart_details():
    """يحوّل قاموس السلة إلى قائمة غنية بالبيانات + الإجمالي.

    يرجع: (items, total) حيث كل عنصر قاموس فيه المنتج والكمية والمجموع الفرعي.
    """
    cart = get_cart()
    items = []
    total = 0
    for product_id_str, qty in cart.items():
        product = query_one(
            "SELECT * FROM products WHERE id = ?", (int(product_id_str),)
        )
        if product is None:
            continue  # منتج حُذف من القاعدة وبقي في سلة قديمة: تجاهله
        subtotal = product["price"] * qty
        items.append({"product": product, "qty": qty, "subtotal": subtotal})
        total += subtotal
    return items, total


@app.context_processor
def inject_cart_count():
    """يجعل cart_count متاحًا في كل القوالب (لشارة السلة في الشريط العلوي).

    في Django يقابلها context processor أيضًا — نفس الفكرة تقريبًا.
    """
    return {"cart_count": sum(get_cart().values())}


# =====================================================================
# 5) المسارات (Routes) — تقابل views.py + urls.py في Django معًا
# =====================================================================
# في Django: تعرّف المسار في urls.py والدالة في views.py.
# في Flask: الديكوريتور @app.route يجمع الاثنين في مكان واحد.

@app.route("/")
def index():
    """الصفحة الرئيسية: قائمة المنتجات + بحث q + فلتر تصنيف category."""
    q = request.args.get("q", "").strip()          # ?q=سماعات
    category = request.args.get("category", "").strip()  # ?category=صوتيات

    # نبني الاستعلام خطوة بخطوة، والقيم دائمًا عبر placeholders (؟)
    # وليس بدمج النصوص — هذا يحمي من SQL Injection.
    # (نكتب ؟ دائمًا، وطبقة القسم (3) تحوّلها لـ %s لو القاعدة PostgreSQL.
    #  ملحوظة لهجة: LIKE في PostgreSQL حساسة لحالة الأحرف اللاتينية
    #  وبديلها ILIKE، أما العربية فلا حالة أحرف لها فلا فرق هنا عمليًا.)
    sql = "SELECT * FROM products WHERE 1=1"
    params = []
    if q:
        sql += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%"])
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY id"

    products = query_all(sql, params)
    categories = [
        row["category"]
        for row in query_all(
            "SELECT DISTINCT category FROM products ORDER BY category"
        )
    ]

    return render_template(
        "index.html",
        products=products,
        categories=categories,
        q=q,
        selected_category=category,
    )


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    """صفحة تفاصيل منتج واحد. <int:...> يعني أن Flask يحوّل الرقم لـ int
    ويرجع 404 تلقائيًا لو لم يكن رقمًا."""
    product = get_product_or_404(product_id)
    return render_template("product.html", product=product)


@app.route("/cart/add/<int:product_id>", methods=["POST"])
def cart_add(product_id):
    """إضافة منتج للسلة. POST لأنها تغيّر حالة (ليست مجرد عرض)."""
    product = get_product_or_404(product_id)

    # الكمية تأتي من فورم صفحة التفاصيل، والافتراضي 1 من صفحة القائمة.
    try:
        qty = int(request.form.get("qty", 1))
    except ValueError:
        qty = 1
    if qty < 1:
        flash("الكمية يجب أن تكون 1 على الأقل.", "error")
        return redirect(url_for("product_detail", product_id=product_id))

    cart = get_cart()
    new_qty = cart.get(str(product_id), 0) + qty

    # فحص المخزون: لا نسمح بكمية في السلة أكبر من المتوفر.
    if new_qty > product["stock"]:
        flash(
            f"المتوفر من «{product['name']}» هو {product['stock']} فقط.",
            "error",
        )
        return redirect(url_for("product_detail", product_id=product_id))

    cart[str(product_id)] = new_qty
    save_cart(cart)
    flash(f"تمت إضافة «{product['name']}» إلى السلة ✅", "success")
    return redirect(url_for("cart_view"))


@app.route("/cart")
def cart_view():
    """عرض السلة والإجمالي."""
    items, total = cart_details()
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/remove/<int:product_id>", methods=["POST"])
def cart_remove(product_id):
    """حذف منتج من السلة نهائيًا."""
    cart = get_cart()
    cart.pop(str(product_id), None)
    save_cart(cart)
    flash("تم حذف المنتج من السلة.", "success")
    return redirect(url_for("cart_view"))


@app.route("/cart/update/<int:product_id>", methods=["POST"])
def cart_update(product_id):
    """تعديل كمية منتج في السلة (qty من الفورم، و0 يعني الحذف)."""
    product = get_product_or_404(product_id)
    try:
        qty = int(request.form.get("qty", 1))
    except ValueError:
        flash("كمية غير صحيحة.", "error")
        return redirect(url_for("cart_view"))

    cart = get_cart()
    if qty <= 0:
        cart.pop(str(product_id), None)
        flash("تم حذف المنتج من السلة.", "success")
    elif qty > product["stock"]:
        flash(
            f"المتوفر من «{product['name']}» هو {product['stock']} فقط.",
            "error",
        )
        return redirect(url_for("cart_view"))
    else:
        cart[str(product_id)] = qty
        flash("تم تحديث الكمية.", "success")
    save_cart(cart)
    return redirect(url_for("cart_view"))


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    """إتمام الشراء: GET يعرض الفورم، وPOST ينشئ الطلب.

    في Django غالبًا تستخدم Form class للتحقق؛ هنا نتحقق يدويًا
    لأن Flask لا يفرض عليك نظام فورمات (توجد إضافة Flask-WTF اختيارية).
    """
    items, total = cart_details()
    if not items:
        flash("سلتك فارغة، أضف منتجات أولًا.", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not phone or not address:
            flash("من فضلك املأ الاسم والهاتف والعنوان.", "error")
            return render_template(
                "checkout.html", items=items, total=total,
                form={"name": name, "phone": phone, "address": address},
            )

        # إعادة فحص المخزون لحظة الشراء (قد يكون تغيّر منذ الإضافة للسلة)
        for item in items:
            if item["qty"] > item["product"]["stock"]:
                flash(
                    f"المتوفر من «{item['product']['name']}» لم يعد يكفي "
                    f"({item['product']['stock']} فقط). عدّل الكمية في السلة.",
                    "error",
                )
                return redirect(url_for("cart_view"))

        db = get_db()
        try:
            # إنشاء الطلب أولًا لنحصل على رقمه — الطريقة تختلف بين
            # القاعدتين (lastrowid مقابل RETURNING id) والطبقة الموحّدة
            # في insert_returning_id تخفي الفرق، فهنا سطر واحد للاثنين.
            order_id = insert_returning_id(
                "INSERT INTO orders (customer_name, phone, address, total)"
                " VALUES (?, ?, ?, ?)",
                (name, phone, address, total),
            )

            # ثم بنود الطلب + إنقاص المخزون، وكلها معاملة واحدة:
            # إما commit واحد يحفظ الكل، أو rollback يلغي الكل.
            for item in items:
                product = item["product"]
                execute(
                    "INSERT INTO order_items"
                    " (order_id, product_id, product_name, unit_price, quantity)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (order_id, product["id"], product["name"],
                     product["price"], item["qty"]),
                )
                execute(
                    "UPDATE products SET stock = stock - ? WHERE id = ?",
                    (item["qty"], product["id"]),
                )
            db.commit()
        except Exception:
            db.rollback()  # لا طلب بلا بنود، ولا مخزون ناقص بلا طلب
            raise

        save_cart({})  # تفريغ السلة بعد نجاح الطلب
        flash("تم استلام طلبك بنجاح 🎉", "success")
        return redirect(url_for("success", order_id=order_id))

    return render_template(
        "checkout.html", items=items, total=total,
        form={"name": "", "phone": "", "address": ""},
    )


@app.route("/success/<int:order_id>")
def success(order_id):
    """صفحة نجاح تعرض رقم الطلب وبنوده."""
    order = query_one("SELECT * FROM orders WHERE id = ?", (order_id,))
    if order is None:
        abort(404)
    items = query_all(
        "SELECT * FROM order_items WHERE order_id = ?", (order_id,)
    )
    return render_template("success.html", order=order, items=items)


# =====================================================================
# 6) نقطة التشغيل
# =====================================================================
# في Django: python manage.py runserver
# في Flask:  python app.py  (وسيرفر التطوير المدمج يكفي للتعلم فقط)

if __name__ == "__main__":
    init_db()
    # نطبع نوع القاعدة فقط (لا الرابط كاملًا، ففيه كلمة السر)
    # حتى تتأكد بنفسك أي قاعدة اشتغلت فعلًا.
    kind = "PostgreSQL (DATABASE_URL)" if _database_url() else "SQLite (shop.db)"
    print(f"قاعدة البيانات: {kind}")
    app.run(host="127.0.0.1", port=5000, debug=True)
