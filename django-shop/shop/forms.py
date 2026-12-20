"""
فورم إتمام الشراء.

لماذا Form class بدل قراءة request.POST يدويًا؟
لأنه يتحقق من البيانات (حقل فاضي؟) ويعرض الأخطاء للمستخدم
ويعيد رسم الحقول بقيمها — كل ده جاهز بدل ما تكتبه بنفسك.
"""
from django import forms


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(
        label="الاسم بالكامل",
        max_length=200,
        widget=forms.TextInput(attrs={"placeholder": "مثال: محمد أحمد"}),
    )
    phone = forms.CharField(
        label="رقم الهاتف",
        max_length=30,
        widget=forms.TextInput(attrs={"placeholder": "01xxxxxxxxx", "dir": "ltr"}),
    )
    address = forms.CharField(
        label="العنوان",
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "المحافظة، المدينة، الشارع..."}),
    )
