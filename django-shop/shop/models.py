"""
نماذج قاعدة البيانات (Models).

كل class هنا = جدول في قاعدة البيانات، وكل حقل = عمود.
Django يحوّل الكود ده لجداول بأوامر makemigrations + migrate.
"""
from django.db import models


class Product(models.Model):
    """منتج واحد في المتجر."""

    name = models.CharField("الاسم", max_length=200)
    emoji = models.CharField("إيموجي", max_length=10, default="📦")
    description = models.TextField("الوصف", blank=True)
    # DecimalField للفلوس دائمًا، وليس Float — لأن float فيه أخطاء تقريب (0.1+0.2)
    price = models.DecimalField("السعر (جنيه)", max_digits=10, decimal_places=2)
    category = models.CharField("التصنيف", max_length=100)
    stock = models.PositiveIntegerField("المخزون", default=0)
    created_at = models.DateTimeField("أُضيف في", auto_now_add=True)

    class Meta:
        ordering = ["id"]  # ترتيب افتراضي ثابت عند العرض

    def __str__(self):
        # ده اللي بيظهر في الأدمن بدل "Product object (1)"
        return f"{self.emoji} {self.name}"

    @property
    def in_stock(self):
        return self.stock > 0


class Order(models.Model):
    """طلب واحد: بيانات العميل + الإجمالي وقت الشراء."""

    customer_name = models.CharField("اسم العميل", max_length=200)
    phone = models.CharField("الهاتف", max_length=30)
    address = models.TextField("العنوان")
    total = models.DecimalField("الإجمالي (جنيه)", max_digits=12, decimal_places=2)
    created_at = models.DateTimeField("تاريخ الطلب", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]  # الأحدث أولًا

    def __str__(self):
        return f"طلب #{self.pk} — {self.customer_name}"


class OrderItem(models.Model):
    """
    سطر واحد داخل طلب: منتج + كمية.

    لماذا price_at_purchase؟
    لأن سعر المنتج ممكن يتغيّر بعد الشراء. لو اعتمدنا على Product.price
    دائمًا، الطلبات القديمة هتتغيّر قيمتها بأثر رجعي. فبننسخ السعر
    لحظة الشراء ونحفظه هنا — دي فاتورة ثابتة لا تتغيّر.
    """

    # ForeignKey = علاقة "كثير لواحد": طلب واحد له أسطر كثيرة.
    # related_name="items" يخلينا نقول order.items.all()
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="items", verbose_name="الطلب"
    )
    # PROTECT: ممنوع حذف منتج موجود في طلبات سابقة (حفاظًا على السجل)
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="order_items", verbose_name="المنتج"
    )
    quantity = models.PositiveIntegerField("الكمية")
    price_at_purchase = models.DecimalField(
        "السعر وقت الشراء (جنيه)", max_digits=10, decimal_places=2
    )

    def __str__(self):
        return f"{self.product.name} × {self.quantity}"

    @property
    def subtotal(self):
        """إجمالي هذا السطر = السعر وقت الشراء × الكمية."""
        return self.price_at_purchase * self.quantity
