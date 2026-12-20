"""
تسجيل النماذج في لوحة الإدارة /admin/
(بعد createsuperuser). من هنا تقدر تضيف منتجات وتشوف الطلبات.
"""
from django.contrib import admin

from .models import Order, OrderItem, Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    # الأعمدة اللي تظهر في قائمة المنتجات بالأدمن
    list_display = ["emoji", "name", "category", "price", "stock"]
    list_filter = ["category"]        # فلتر جانبي بالتصنيف
    search_fields = ["name"]          # خانة بحث بالاسم
    list_editable = ["price", "stock"]  # تعديل سريع من القائمة نفسها


class OrderItemInline(admin.TabularInline):
    """أسطر الطلب تظهر داخل صفحة الطلب نفسه في الأدمن."""

    model = OrderItem
    extra = 0
    readonly_fields = ["product", "quantity", "price_at_purchase"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "customer_name", "phone", "total", "created_at"]
    search_fields = ["customer_name", "phone"]
    readonly_fields = ["total", "created_at"]
    inlines = [OrderItemInline]
