# النشر المجاني من غير كارت: PythonAnywhere (نسخة Django)

Render طلبت كارت للتحقق، فالبديل المجاني من غير كارت هو
**PythonAnywhere**: خطة Beginner المجانية بتشغّل موقع Django واحدًا
على دومين فرعي جاهز `USERNAME.pythonanywhere.com`، وقاعدة SQLite
بتشتغل عليها وبتفضل محفوظة على القرص (على عكس Render).
حدود الخطة المجانية: موقع واحد، مساحة 512MB، والموقع بيحتاج
تجديدًا بضغطة زر كل شهر عشان ما يقفش.

## الخطوات

### 1) الحساب
اعمل حسابًا مجانيًا (Beginner) على pythonanywhere.com.
**اختار اسم المستخدم بعناية** لأنه هيبقى جزءًا من لينك موقعك:
`اسمك.pythonanywhere.com`.

### 2) هات الكود على PythonAnywhere
من تبويب **Consoles** افتح **Bash**، وبعدين حسب اختيارك:

- لو المستودع بقى Public على GitHub:
  ```bash
  git clone https://github.com/mroshdeai2016-oss/ecommerce-python-learning.git
  ```
- لو فضّلته Private: ارفع ملف `ecommerce-python-learning.zip`
  من تبويب **Files**، وبعدين في الـ Bash:
  ```bash
  unzip ecommerce-python-learning.zip
  ```

### 3) البيئة والمكتبات وقاعدة البيانات
في نفس الـ Bash (بدّل USERNAME باسمك لو ظهر في أي مسار):

```bash
mkvirtualenv --python=/usr/bin/python3.11 django-shop
cd ~/ecommerce-python-learning/django-shop
pip install "Django>=5.0,<6.0" whitenoise
python manage.py migrate
python manage.py seed_demo
python manage.py collectstatic --noinput
```

ملحوظة: هنا بنثبّت Django وWhiteNoise بس، لأن قاعدة البيانات
SQLite محلية ومش محتاجين psycopg ولا gunicorn على PythonAnywhere
(هي عندها سيرفرها الخاص)، وكمان عشان نوفر مساحة الخطة المجانية.

### 4) إنشاء الموقع من تبويب Web
1. **Add a new web app** ← اختر دومينك الفرعي ←
   **Manual configuration** (مش Django الجاهزة) ← Python 3.11.
2. **Source code**: `/home/USERNAME/ecommerce-python-learning/django-shop`
3. **Virtualenv**: `/home/USERNAME/.virtualenvs/django-shop`
4. افتح ملف **WSGI configuration file**، امسح محتواه، والصق محتوى
   `django-shop/pythonanywhere_wsgi.py`، وبدّل USERNAME باسمك
   وقيمة SECRET_KEY بنص سري طويل من عندك، واحفظ.
5. في **Static files** ضيف سطرًا:
   - URL: `/static/`
   - Directory: `/home/USERNAME/ecommerce-python-learning/django-shop/staticfiles`
6. فعّل **Force HTTPS** لو ظهر، وبعدين اضغط **Reload**.

### 5) افتح اللينك
`https://USERNAME.pythonanywhere.com` — المفروض تشوف المتجر
والمنتجات الستة. لو ظهر خطأ، بص على **Error log** في تبويب Web،
وابعت آخر سطوره للي بيساعدك.

## ملحوظات مهمة

- **التجديد الشهري**: الموقع المجاني بيقف بعد شهر لو ما جددتوش
  بضغطة زر من تبويب Web. حط تذكيرًا شهريًا.
- **تحديث الكود بعدين**: لو المستودع Public، التحديث بـ
  `git pull` في الـ Bash ثم Reload. لو بالـ zip، هترفع الملفات
  المعدّلة يدويًا من Files.
- دي نسخة Django بس. Flask تقدر تتنشر هنا برضه بنفس الأسلوب،
  أما FastAPI فدعمها على PythonAnywhere لسه تجريبي، فخليها
  لمرحلة تانية.
- لما يبقى معاك كارت أو الموقع يكبر، ملفات Render جاهزة في
  المشروع زي ما هي، والنقل وقتها خطوة صغيرة.
