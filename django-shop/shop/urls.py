"""
روابط تطبيق المتجر.

كل path: (العنوان، الـ view اللي هيشتغل، اسم اختياري).
الاسم name= مهم: في القوالب نكتب {% url 'cart' %} بدل كتابة
العنوان يدويًا، فلو غيّرت العنوان هنا الروابط تتحدّث تلقائيًا.
<int:product_id> يعني: جزء من العنوان رقم صحيح، يصل للـ view كمتغير.
"""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("product/<int:product_id>/", views.product_detail, name="product_detail"),
    path("cart/add/<int:product_id>/", views.cart_add, name="cart_add"),
    path("cart/", views.cart_detail, name="cart"),
    path("cart/remove/<int:product_id>/", views.cart_remove, name="cart_remove"),
    path("cart/update/<int:product_id>/", views.cart_update, name="cart_update"),
    path("checkout/", views.checkout, name="checkout"),
    path("success/<int:order_id>/", views.success, name="success"),
]
