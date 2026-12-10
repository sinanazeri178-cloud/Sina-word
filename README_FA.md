# SINA TRANSLATE — Android / GitHub APK project

این پروژه نسخه وب برنامه `main.py` را به HTML/CSS/JavaScript تبدیل می‌کند و آن را داخل یک Android WebView قرار می‌دهد تا GitHub Actions فایل APK بسازد.

## امکانات منتقل‌شده
- مترجم آنلاین با انتخاب زبان مبدأ و مقصد و تشخیص خودکار زبان
- SINA AI با API سازگار با قالب OpenAI Chat Completions
- تاریخچه ترجمه‌ها (ذخیره محلی روی دستگاه)
- شش پوسته رنگی
- بازکردن فایل متنی و ذخیره ترجمه
- تنظیمات endpoint، مدل، API key، temperature و system prompt

## ساخت APK با GitHub
1. یک مخزن جدید در GitHub بساز.
2. محتویات ZIP را در ریشه مخزن قرار بده و commit/push کن.
3. به زبانه **Actions** برو.
4. workflow با نام **Build SINA TRANSLATE APK** را اجرا کن (یا بعد از push خودکار اجرا می‌شود).
5. در اجرای موفق، از بخش **Artifacts** فایل `SINA-TRANSLATE-APK` را دانلود کن. داخل آن `app-debug.apk` قرار دارد.

## نکته مهم درباره AI API Key
کلید API که در تنظیمات برنامه وارد می‌شود روی دستگاه در localStorage ذخیره می‌شود و درخواست AI مستقیماً از برنامه به endpoint می‌رود. برای انتشار عمومی/تجاری، کلید شخصی را داخل برنامه قرار ندهید؛ بهتر است یک backend امن واسط بسازید. ترجمه گوگل نیز به اینترنت نیاز دارد و سرویس/endpoint عمومی ممکن است در آینده محدود یا تغییر کند.

## اطلاعات فنی
- Android application ID: `com.sina.translate`
- حداقل Android: API 23
- خروجی فعلی: Debug APK (برای نصب و تست)
- برای انتشار در Google Play باید نسخه release، امضای امن و تنظیمات انتشار جداگانه اضافه شود.
