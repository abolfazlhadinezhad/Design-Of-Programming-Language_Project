# بازتولید و بررسی گزارش فارسی

اجرای خود زبان فقط Python 3.11+ و کتابخانهٔ استاندارد می‌خواهد.
ابزارهای این صفحه صرفاً برای مستندسازی‌اند و به PyMuPDF دارای
`insert_htmlbox`/Story و Pillow نیاز دارند. در محیط تولید، PyMuPDF 2.2
و فایل‌های فونت محلی موجود بودند؛ backend HTML آن متن RTL را shape می‌کند.

## ورودی‌ها و فرمان‌های واقعی

1. نسخهٔ مجاز فونت‌های IRANSansX-Regular.ttf و IRANSansX-Bold.ttf را
   در `font/` قرار دهید؛ مجوز فونت همراه این repository عرضه نمی‌شود.
2. در صورت نیاز ابزارهای اختیاری تولید سند را در محیط خود نصب کنید:
   `python -m pip install PyMuPDF Pillow`. این دستور پیش‌نیاز runtime نیست.
3. از ریشهٔ پروژه فرمان‌های زیر را اجرا کنید:

```powershell
python docs/scripts/verify_project.py
python docs/scripts/generate_figures.py
python docs/scripts/build_report.py
```

فرمان اول تست‌ها، همهٔ مثال‌ها و شش اجرای مناسب VM را واقعاً اجرا
می‌کند و شواهد را در docs/figures می‌نویسد. فرمان دوم SVGهای قابل
ویرایش مطابق پیاده‌سازی را می‌سازد. فرمان سوم از منبع UTF-8 یعنی
`docs/report-source.html`، داده‌های verification و source مثال‌ها
استفاده می‌کند. برای اصلاح متن، همین منبع HTML را ویرایش کنید.
مسیر فونت‌ها relative به ریشهٔ پروژه است؛ مسیر شخصی در منبع ثبت نشده است.

## فایل‌های خروجی

- `docs/report.pdf`: گزارش نهایی A4، ۲۴ صفحه، دارای bookmark و شمارهٔ صفحه.
- `docs/figures/report-qa.json`: اندازهٔ همهٔ صفحات، نام فونت فارسی و نتیجهٔ render.
- `docs/figures/report-review-01.png` تا `report-review-04.png`: contact sheet
  واقعی از تمام صفحات PDF نهایی؛ این‌ها screenshot ترمینال نیستند.
- `docs/figures/test-results.txt` و `examples-output.txt`: خروجی متنی واقعی.
- `docs/.build/`: فایل‌های میانی و render تک‌صفحه؛ ignored و غیرقابل انتشار عمومی.

## فونت و نشر

تمام متن فارسی در نسخهٔ رندرشده با IRANSansX Regular/Bold ساخته و نام
فونت تمام spanهای فارسی بررسی می‌شود. کدها و فرمول‌ها LTR هستند.
نسخهٔ عمومی PDF به مسیرهای برداری تبدیل شده است و هیچ font program
در آن embed نشده؛ raw TTF نیز در Git نیست. بنابراین متن PDF عمومی
قابل انتخاب/جست‌وجو نیست؛ منبع HTML و اسناد Markdown قابل ویرایش و
جست‌وجو هستند. این تبدیل جای مجوز معتبر برای استفادهٔ تألیفی فونت
را نمی‌گیرد؛ فایل‌های محلی از طرف کاربر ارائه شده‌اند.

PROJECT.pdf نیز به‌عنوان ورودی محلی درس حفظ شده و به‌دلیل نبود مجوز
بازنشر عمومیِ ارائه‌شده، در GitHub کپی نشده است. این تصمیم هیچ فایل
کاربر را حذف نمی‌کند. فایل‌های font/README.md و .gitignore این مرز را
در clone عمومی نیز توضیح می‌دهند.
