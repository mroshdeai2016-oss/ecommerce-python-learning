"""
الـ Views: دوال تستقبل طلب المتصفح (request) وترجع ردًا (response).

نمط متكرر هتشوفه كتير:
- GET  = المستخدم يطلب صفحة (عرض فقط، لا يغيّر بيانات)
- POST = المستخدم يرسل فورم (يغيّر بيانات: إضافة للسلة، إنشاء طلب)
- بعد POST ناجح نعمل redirect لصفحة GET — عشان لو عمل Refresh
  المتصفح ما يكررش الإرسال (نمط اسمه Post/Redirect/Get).

السلة والـ session:
ليه session مش قاعدة بيانات؟ لأن الزائر لسه ما سجّلش دخول وما اشتراش،
فالسلة مؤقتة وتخص متصفحه هو. الـ session قاموس محفوظ عند السيرفر
ومربوط بكوكي عند الزائر. بنحفظ فيه dict بسيط: {"3": 2} يعني
المنتج رقم 3 كميته 2. المفاتيح نصوص (str) لأن الـ session بتتخزن JSON،
و JSON مفاتيحه نصوص دائمًا.
"""
from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CheckoutForm
from .models import Order, OrderItem, Product


# ---------------------------------------------------------------------------
# دوال مساعدة للسلة
# ---------------------------------------------------------------------------

def get_cart(request):
    """رجّع قاموس السلة من الـ session (أو قاموس فاضي لو مفيش)."""
    return request.session.get("cart", {})


def save_cart(request, cart):
    """احفظ السلة وعلّم الـ session إنها اتغيّرت عشان تتخزن فعلًا."""
    request.session["cart"] = cart
    request.session.modified = True


def cart_items_with_products(request):
    """
    حوّل قاموس السلة {"3": 2} لقائمة فيها المنتج والكمية وإجمالي السطر.
    بنجيب المنتجات من قاعدة البيانات دفعة واحدة (id__in) بدل استعلام لكل منتج.
    """
    cart = get_cart(request)
    products = Product.objects.filter(id__in=cart.keys())
    items = []
    total = Decimal("0")
    for product in products:
        quantity = cart[str(product.id)]
        subtotal = product.price * quantity
        items.append({"product": product, "quantity": quantity, "subtotal": subtotal})
        total += subtotal
    return items, total


# ---------------------------------------------------------------------------
# عرض المنتجات
# ---------------------------------------------------------------------------

def product_list(request):
    """GET / — قائمة المنتجات + بحث q + فلتر تصنيف category."""
    products = Product.objects.all()

    # request.GET = ما بعد علامة ؟ في العنوان، مثال: /?q=ماوس&category=صوتيات
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()

    if query:
        # __icontains = يحتوي على النص بدون حساسية لحالة الأحرف
        products = products.filter(name__icontains=query)
    if category:
        products = products.filter(category=category)

    # قائمة التصنيفات الموجودة فعلًا (بدون تكرار) لعرضها في الفلتر
    categories = (
        Product.objects.values_list("category", flat=True).distinct().order_by("category")
    )

    context = {
        "products": products,
        "categories": categories,
        "query": query,
        "selected_category": category,
        "cart_count": sum(get_cart(request).values()),
    }
    return render(request, "shop/product_list.html", context)


def product_detail(request, product_id):
    """GET /product/<id>/ — تفاصيل منتج واحد (أو 404 لو مش موجود)."""
    product = get_object_or_404(Product, id=product_id)
    context = {"product": product, "cart_count": sum(get_cart(request).values())}
    return render(request, "shop/product_detail.html", context)


# ---------------------------------------------------------------------------
# السلة
# ---------------------------------------------------------------------------

@require_POST  # الإضافة تغيّر بيانات، فممنوع تتم بـ GET (رابط عادي)
def cart_add(request, product_id):
    """POST /cart/add/<id>/ — أضف منتجًا للسلة مع فحص المخزون."""
    product = get_object_or_404(Product, id=product_id)
    cart = get_cart(request)
    key = str(product.id)
    new_quantity = cart.get(key, 0) + 1

    if new_quantity > product.stock:
        messages.error(request, f"عذرًا، المتاح من «{product.name}» هو {product.stock} فقط.")
    else:
        cart[key] = new_quantity
        save_cart(request, cart)
        messages.success(request, f"أُضيف «{product.name}» إلى السلة.")

    # ارجع لنفس الصفحة اللي جيت منها (HTTP_REFERER) أو للرئيسية
    return redirect(request.META.get("HTTP_REFERER") or "product_list")


def cart_detail(request):
    """GET /cart/ — عرض السلة والإجمالي."""
    items, total = cart_items_with_products(request)
    context = {"items": items, "total": total, "cart_count": sum(get_cart(request).values())}
    return render(request, "shop/cart.html", context)


@require_POST
def cart_remove(request, product_id):
    """POST /cart/remove/<id>/ — احذف منتجًا من السلة نهائيًا."""
    cart = get_cart(request)
    cart.pop(str(product_id), None)  # pop مع قيمة افتراضية: لا خطأ لو مش موجود
    save_cart(request, cart)
    messages.success(request, "حُذف المنتج من السلة.")
    return redirect("cart")


@require_POST
def cart_update(request, product_id):
    """POST /cart/update/<id>/ — عدّل الكمية (qty من الفورم، 0 = حذف)."""
    product = get_object_or_404(Product, id=product_id)

    # قيمة الفورم بتوصل كنص، فلازم نحوّلها لرقم ونتعامل مع الإدخال الغلط
    try:
        quantity = int(request.POST.get("qty", "1"))
    except ValueError:
        quantity = 1

    cart = get_cart(request)
    if quantity <= 0:
        cart.pop(str(product_id), None)
        messages.success(request, f"حُذف «{product.name}» من السلة.")
    elif quantity > product.stock:
        messages.error(request, f"عذرًا، المتاح من «{product.name}» هو {product.stock} فقط.")
        return redirect("cart")  # لا نغيّر الكمية الحالية
    else:
        cart[str(product_id)] = quantity
        messages.success(request, "حُدّثت الكمية.")

    save_cart(request, cart)
    return redirect("cart")


# ---------------------------------------------------------------------------
# إتمام الشراء
# ---------------------------------------------------------------------------

def checkout(request):
    """
    GET  /checkout/ — اعرض فورم الاسم/الهاتف/العنوان + ملخص السلة.
    POST /checkout/ — أنشئ Order + OrderItem، انقص المخزون، فرّغ السلة.
    """
    items, total = cart_items_with_products(request)

    if not items:
        messages.error(request, "سلتك فارغة، أضف منتجًا أولًا.")
        return redirect("product_list")

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            # transaction.atomic: كل العمليات دي تنجح معًا أو تفشل معًا.
            # لو حصل خطأ في النص، مش هنلاقي طلب ناقص أو مخزون منقوص بلا طلب.
            with transaction.atomic():
                # إعادة فحص المخزون لحظة الشراء: ممكن يكون اتغيّر
                # من وقت ما المنتج اتضاف للسلة (عميل تاني اشترى مثلًا).
                for item in items:
                    # select_for_update يقفل الصف حتى نهاية الـ transaction
                    product = Product.objects.select_for_update().get(id=item["product"].id)
                    if item["quantity"] > product.stock:
                        messages.error(
                            request,
                            f"عذرًا، المتاح من «{product.name}» الآن هو {product.stock} فقط.",
                        )
                        return redirect("cart")
                    item["product"] = product  # النسخة المقفولة الأحدث

                # الإجمالي يُحسب من جديد من الأسعار الحالية في السيرفر،
                # ولا نثق أبدًا في أي رقم يبعته المتصفح.
                total = sum(
                    (item["product"].price * item["quantity"] for item in items),
                    Decimal("0"),
                )

                order = Order.objects.create(
                    customer_name=form.cleaned_data["customer_name"],
                    phone=form.cleaned_data["phone"],
                    address=form.cleaned_data["address"],
                    total=total,
                )
                for item in items:
                    product = item["product"]
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity=item["quantity"],
                        price_at_purchase=product.price,  # نسخ السعر لحظة الشراء
                    )
                    product.stock -= item["quantity"]
                    product.save(update_fields=["stock"])

            # الطلب تم: فرّغ السلة وروح لصفحة النجاح
            save_cart(request, {})
            return redirect("success", order_id=order.id)
    else:
        form = CheckoutForm()

    context = {
        "form": form,
        "items": items,
        "total": total,
        "cart_count": sum(get_cart(request).values()),
    }
    return render(request, "shop/checkout.html", context)


def success(request, order_id):
    """GET /success/<order_id>/ — صفحة نجاح برقم الطلب."""
    order = get_object_or_404(Order, id=order_id)
    context = {"order": order, "cart_count": sum(get_cart(request).values())}
    return render(request, "shop/success.html", context)
