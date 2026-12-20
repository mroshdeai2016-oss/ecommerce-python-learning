"""روابط المشروع الرئيسية: الأدمن + روابط تطبيق shop."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # كل روابط المتجر معرّفة في shop/urls.py ونضمّنها هنا في الجذر /
    path("", include("shop.urls")),
]
