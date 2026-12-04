# گزارش فاز ششم NITLang: Pattern Matching و Integration Testing

تاریخ بررسی: ۲۰۲۶-۱۲-۰۴ — محیط اجرا: Windows، Python 3.13.13.

## بررسی اولیه و فرض تعداد اعضا

در آغاز، `AGENTS.md`، تمام صفحات مرتبط `docs/PROJECT.pdf`، مستندات
زبان، تاریخچه و وضعیت Git بررسی شدند و هر ۲۳۱ تست قبلی موفق بود.
برای انتخاب extension، فایل‌ها و مستندات مخزن از نظر اطلاعات اعضا و
CONTRIBUTIONS بررسی شدند. تعداد اعضا صریحاً مشخص نشده است.

بنابراین طبق درخواست، **پروژه فعلاً فردی فرض شده است**. این یک فرض
اجرایی است، نه تأیید قطعی تعداد اعضا. فقط Pattern Matching انتخاب و
پیاده‌سازی شد. Lazy Evaluation اضافه نشده و ارزیابی تابع‌ها همچنان
Eager/Call-by-Value است. اگر پروژه بعداً دونفره اعلام شود، extension
دوم و سهم واقعی اعضا هنوز باید تکمیل شوند.

صفحهٔ ۱۳ PDF حداقل یک extension برای فردی و دو extension متفاوت
برای دونفره می‌خواهد. Match قابلیت واقعی زبان است و صرفاً یک تابع
کتابخانه‌ای یا alias برای if نیست.

## رفتار و طراحی Pattern Matching

نمونهٔ درخواست در `examples/11_match.nit` با همان ساختار اجرا می‌شود:

```nit
let x = 2
let result = match x {
    1 -> "one"
    2 -> "two"
    _ -> "other"
}
print(result)
```

خروجی واقعی:

```text
two
```

قراردادها:

- match یک expression است و در initializer، assignment، آرگومان،
  return، lambda و عبارت بزرگ‌تر قابل استفاده است.
- subject از نوع int، bool یا string است و دقیقاً یک بار ارزیابی می‌شود.
- pattern فقط literal هم‌نوع یا wildcard است. integer pattern منفی
  مثل `-12` نیز مجاز است؛ expression منفی همچنان به‌شکل `0 - 12` است.
- ترتیب armها حفظ می‌شود؛ اولین pattern منطبق انتخاب می‌شود. تکرار
  literal ممنوع نشده است و در آن حالت اولین مورد برنده است.
- فقط expression شاخهٔ منتخب اجرا می‌شود. شاخهٔ انتخاب‌نشده می‌تواند
  expression دارای خطای runtime مثل `10 / 0` باشد و اجرا نشود؛ اما
  باید از نظر static type معتبر باشد.
- دقیقاً یک wildcard به‌شکل `_` باید آخر قرار گیرد. این تصمیم بدون
  تحلیل پوشش پیچیده، match را exhaustive می‌کند؛ حتی برای bool هم
  wildcard نهایی لازم است.
- `_` فقط در جای pattern نقش wildcard دارد و هیچ binding ایجاد
  نمی‌کند. بیرون آن جایگاه همان identifier معمولی است.
- نتیجهٔ همهٔ شاخه‌ها باید value و نوعشان سازگار باشد؛ قواعد join
  ساختاری قبلی برای list، ancestor مشترک objectها و امضای function/
  reference دوباره استفاده شده است. void نتیجهٔ معتبر arm نیست.
- destructuring، pattern متغیری، nested pattern، guard و ADT اضافه
  نشده‌اند. خود match می‌تواند expression داخل یک arm باشد.

## پیاده‌سازی در لایه‌های واقعی زبان

| لایه | تغییر |
| --- | --- |
| Lexer | keyword جدید match؛ underscore به‌طور سراسری رزرو نشد |
| Parser | خواندن subject، literal/wildcard، arrow و expression هر arm |
| AST | گره‌های صریح Match و MatchArm؛ None در pattern علامت wildcard است |
| Desugaring | عبور بازگشتی از subject و armها برای پردازش and و ساختارهای قبلی |
| Type Checker | نوع subject/pattern، wildcard نهایی و بررسی تمام نتایج پیش از اجرا |
| Interpreter | ذخیرهٔ subject یک بار، تطبیق دقیق نوع/مقدار و ارزیابی یک arm |
| Compiler/VM | رد صریح Match با Unsupported Feature؛ opcode یا fallback تازه نداریم |

Match در Core AST باقی می‌ماند و پیاده‌سازی مستقل در Interpreter
دارد؛ به تابع کمکی یا خروجی ثابت تبدیل نشده است. matcher از برابری
همراه با یکسان‌بودن دقیق نوع استفاده می‌کند تا bool در Python با int
اشتباه نشود. برای AST غیر exhaustive در صورت دورزدن checker، خطای
Runtime کنترل‌شده وجود دارد؛ مسیر CLI همیشه ابتدا checker را اجرا می‌کند.

کامنت‌های کوتاهِ ضروری برای دفاع پروژه، نمایش wildcard، بررسی حتی
شاخه‌های unreachable و دلیل نگهداری یک‌بارهٔ subject را توضیح می‌دهند.
بازنویسی معماری، پاک‌سازی سلیقه‌ای یا افزودن dependency انجام نشد.

## تست‌های ترکیبی

تست‌های جدید، علاوه بر syntax و نوع و اجرای جداگانهٔ match، این
ترکیب‌ها را با نام‌ها و داده‌های متفاوت اجرا می‌کنند:

| ترکیب | شاهد اجرایی |
| --- | --- |
| Closure + local state + reference mutation | سه جفت ورودی مختلف و دو closure مستقل |
| Function + Reference + Match assignment | تغییر Cell هدف مطابق pattern رشته‌ای |
| List + Lambda + Function + Match | map و تولید label برای چند مقدار |
| Recursion + Match | product(0) و product(6) با خروجی ۱ و ۷۲۰ |
| Match + captured parameter | دو تابع برگشتی با baseهای متفاوت |
| Match result + Reference | نگهداری alias واقعی مقصد و mutation آن |
| Match result + object subtyping | join به والد و dispatch روی فرزند واقعی |
| Inheritance + Exception + Match | override با خروجی عادی و throw برای ورودی نامعتبر |
| Selected Match arm + throw | انتقال exception به نزدیک‌ترین handler |
| Match + constructor/field + and | پیمایش درست expressionها توسط Desugarer |
| For + while + shadowing + and + VM | اجرای یک برنامه با دو backend و مقایسهٔ خروجی |
| خطای Type در ترکیب قابلیت‌ها | رد پیش از هر output؛ از جمله arm انتخاب‌نشده |

تست‌های اختصاصی همچنین first-match، duplicate literal، wildcard،
تفکیک bool/int، نتیجهٔ تابعی/لیستی، الگوهای منفی و بزرگ، ارزیابی
دقیقاً یک‌بارهٔ subject و اجراشدن فقط arm منتخب را بررسی می‌کنند.

## بررسی مثال‌ها و الزامات PDF

فایل `examples/13_pdf_examples.nit` مثال‌های اجرایی زبان را از صفحات
۳ تا ۱۱ در یک برنامه جمع می‌کند: primitiveها، عملگر، lexical scope،
if/while، add و fact، lambda و map، makeAdder، reference، for/and،
Point، Animal/Dog و try/catch. قطعه‌های PDF که به context نیاز دارند،
با مقدار اولیه و print برای مشاهدهٔ نتیجه احاطه شده‌اند؛ syntax اصلی
عوض نشده است. مثال‌های عمداً نامعتبر PDF در تست‌های منفیِ جداگانه
اجرا می‌شوند تا مانع اجرای همهٔ نمونه‌های مثبت نشوند.

تست‌های منفی شامل `"hello" - 10`، annotation ناسازگار، آرگومان
نامعتبر add، identifier تعریف‌نشده و تقسیم بر صفر هستند. CLI برای
هرکدام category صحیح و کد خروج غیرصفر می‌دهد و traceback ندارد.

[requirements-checklist.md](requirements-checklist.md) برای هر الزام
PDF، وضعیت واقعی، فایل کد، شناسهٔ تست، نمونه و محدودیت را ثبت می‌کند.
نام فایل‌ها و شناسه‌های تست آن با فایل‌های موجود و discovery واقعی
unittest تطبیق داده شدند. این جدول بین اجرای runtime و مدارک نظری
یا ارائهٔ انسانی تفاوت می‌گذارد.

## موارد باز که Completed نیستند

بررسی کامل PDF نشان می‌دهد قابلیت‌های اجراییِ ثبت‌شده شواهد تست
دارند، اما **کل پروژهٔ PDF هنوز کامل نیست**:

- قواعد Operational Semantics برای arithmetic، lookup، conditional
  و function call هنوز مستند نشده‌اند.
- نمونهٔ Denotational Semantics هنوز تهیه نشده است.
- دو مثال Hoare Logic همراه precondition، program، postcondition و
  استدلال درستی هنوز تهیه نشده‌اند؛ تست اجرایی جای proof را نمی‌گیرد.
- تعداد اعضا تأیید نشده؛ اگر دونفره باشد، extension دوم و CONTRIBUTIONS
  با اطلاعات واقعی لازم است.
- گزارش نهایی یکپارچه/PDF، بسته‌بندی نهایی و ارائهٔ انسانی انجام نشده‌اند.

این موارد در checklist با Pending، Partial، Conditional یا Human
review آمده‌اند؛ اجرای یک trace یا موفقیت تست به‌جای انجام آن‌ها
حساب نشده است. ساخت PDF و push نهایی در این فاز درخواست نشده بود
و انجام نشد.

## دستورها و نتایج واقعی

```powershell
python -m unittest discover -v
python -m unittest -v
python -m nitlang examples/11_match.nit
python -m nitlang examples/12_integration.nit
python -m nitlang examples/13_pdf_examples.nit
python -m nitlang examples/14_vm_integration.nit
python -m nitlang examples/14_vm_integration.nit --vm
git diff --check
```

مجموعهٔ تست از **۲۳۱ به ۲۷۴ test method** رسید؛ هر ۲۷۴ تست موفق‌اند
و ۴۳ test method جدید اضافه شده است. subTestهای جدولی جداگانه در
این عدد شمرده نشده‌اند. تست‌های پنج فاز قبل همچنان در اجرای کامل
حضور دارند. تمام ۱۴ فایل نمونه با Interpreter اجرا شدند و همگی کد
خروج صفر و stderr خالی داشتند.

نمونه‌های ۰۱، ۰۹، ۱۰ و ۱۴ داخل subset هستند و با VM نیز اجرا شدند؛
خروجی آن‌ها با Interpreter یکسان بود. نمونهٔ ۱۱ با --vm عمداً رد شد:

```text
Unsupported Feature at 3:14: VM backend does not support match expressions
```

در این حالت stdout خالی و کد خروج ۱ بود. همان رفتار برای listing
نیز تست شده است و هیچ اجرای مخفی با Interpreter انجام نمی‌شود.

خروجی `examples/12_integration.nit`:

```text
[6, 8, 11]
7
negative input
[zero, positive]
```

خروجی `examples/14_vm_integration.nit` برای هر دو backend:

```text
14
local
14
```

خروجی `examples/13_pdf_examples.nit`:

```text
true
true
Ali
70
20
10
small
10
30
120
10
[2, 4, 6, 8]
8
20
0
1
2
3
4
false
3
4
Woof
invalid value
```

خروجی نمونه‌های ۰۱ تا ۱۰ نیز مانند پایان فاز پنجم باقی ماند. expected
outputهای تست با اجرای واقعی parser، checker، Interpreter یا VM
مقایسه می‌شوند؛ هیچ خروجی نمونه‌ای داخل engine hard-code نشده است.

## فایل‌ها و کامیت‌ها

فایل‌های کد تغییرکرده: lexer، parser، nodes، desugar، checker،
interpreter و فقط پیام Unsupported Feature در compiler. VM و
instruction set تغییر نکردند. فایل‌های تست جدید عبارت‌اند از
`tests/test_match_parser.py`، `tests/test_match.py` و `tests/test_integration.py`.
نمونه‌های ۱۱ تا ۱۴، checklist و همین گزارش اضافه شدند؛ README و
language-spec و توضیح subset در bytecode.md نیز به‌روز شدند.

| شناسه | پیام |
| --- | --- |
| `5921d70` | `feat: add literal match expression syntax` |
| `2806f94` | `feat: evaluate and statically validate pattern matching` |
| `1a53de6` | `test: cover cross-feature execution and PDF examples` |

مستندات در کامیت مستقل با پیام
`docs: add requirements traceability and phase six results` ثبت می‌شوند؛
شناسهٔ آن با `git log -1 --oneline` قابل مشاهده است. push، تغییر
remote، تغییر شاخه یا بازنویسی تاریخچه انجام نشده است.

تغییر قبلی AGENTS و PDF/font ثبت‌نشده حفظ شدند. فایل PDF تازه‌ای
تولید نشده، نام یا سهم عضوی حدس زده نشده و dependency یا framework
جدیدی اضافه نشده است.
