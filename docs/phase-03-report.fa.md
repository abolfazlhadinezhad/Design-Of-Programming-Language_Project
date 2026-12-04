# گزارش فاز سوم NITLang: حافظه، Reference و Desugaring

تاریخ: ۲۰۲۶-۱۲-۰۴ — محیط اجرا: Windows، Python 3.13.13.

## محدوده و بررسی اولیه

پیش از تغییر، `AGENTS.md`، مستندات، تاریخچه و وضعیت Git و صفحات مرتبط
`docs/PROJECT.pdf` بررسی شدند: صفحهٔ ۷ برای مدل حافظه و reference،
صفحهٔ ۸ برای Surface/Core و desugaring و صفحات ۸ و ۹ برای بررسی نوع.
هر ۸۶ تست موجود موفق بود. معماری و قابلیت‌های قبلی حفظ شده‌اند.

دامنهٔ این اجرا مطابق درخواست صریح فاز سوم است: مدل سادهٔ حافظه،
reference و mutation، و فقط دو sugar یعنی `for ... in range(...)` و
`and`. بخش advanced extension در نقشهٔ راه در این اجرا درخواست نشده
بود و اضافه نشد. وارد فاز چهارم نشده‌ایم.

تغییر ازقبل‌موجود `AGENTS.md` و فایل‌ها/پوشه‌های ثبت‌نشدهٔ
`docs/PROJECT.pdf` و `font/` دست‌کاری یا وارد کامیت‌ها نشده‌اند.

## مدل واقعی حافظه

چهار مفهوم در کد جدا هستند:

| مفهوم | نمایش در پیاده‌سازی |
| --- | --- |
| Variable | نامی در جدول یک `Environment` |
| Memory Location | یک شیء `Cell` با هویت مستقل |
| Value | محتوای فعلی `Cell.value`، مانند عدد، تابع، لیست یا reference |
| Reference | مقدار `Reference` که فیلد `target` آن یک Cell موجود است |

`Environment.define` برای هر تعریف یک Cell تازه می‌سازد. خواندن متغیر
محتوای Cell را می‌دهد و `=` همان Cell را به‌روز می‌کند. بنابراین
`let copy = a` برای مقدار عددی اتصال و موقعیت مستقلی می‌سازد.

`ref a` موقعیت نزدیک‌ترین متغیر lexical به نام `a` را نگه می‌دارد.
`b := 20` ابتدا reference موجود در `b` را ارزیابی و سپس محتوای Cell
هدف را عوض می‌کند؛ مقدار عددی فعلی `a` را کپی نمی‌کند.
چند reference یا چند کپی از یک reference می‌توانند یک Cell مشترک داشته
باشند. `b = ref other` خود مقدار reference داخل Cell مربوط به `b` را
عوض می‌کند و کپی‌های قبلی آن را به مقصد دیگری منتقل نمی‌کند.

هدف `:=` یک بار و پیش از سمت راست ارزیابی می‌شود. اگر سمت راست
reference variable را به مقصد دیگری وصل کند، نوشتن جاری همچنان در
موقعیتی انجام می‌شود که از ابتدا انتخاب شده بود. برای این ترتیب نیز
تست مستقل وجود دارد.

## هماهنگی با Environment و Closure

زنجیرهٔ والدهای Environment حفظ شده است. `capture()` نگاشت نام‌ها به
Cellها را کپی می‌کند، اما خود Cellها مشترک باقی می‌مانند. این طراحی
نام‌های قابل‌مشاهده هنگام تعریف را ثابت نگه می‌دارد و در عین حال تغییر
محتوای همان موقعیت‌ها را در closure نشان می‌دهد.

هر فراخوانی تابع برای پارامترها Cellهای محلی تازه دارد. اگر پارامتر
مقدار Reference دریافت کند، کپی مقدار reference به همان مقصد اشاره
می‌کند؛ پس `:=` روی مقصد مشترک اثر می‌گذارد، ولی assignment معمولی به
خود پارامتر، متغیر فراخواننده را دوباره bind نمی‌کند. Call-by-value
و lexical scope قبلی حفظ شده‌اند.

Cell محلی تا زمانی که یک reference یا closure آن را نگه دارد زنده
می‌ماند. تستی وجود دارد که تابع، reference یک متغیر محلی را برمی‌گرداند
و closure دیگری همان متغیر را می‌خواند؛ نوشتن پس از پایان تابع در
خروجی closure دیده می‌شود. تست‌های دیگر استقلال closureها و shadowing
را نیز بررسی می‌کنند. مدیریت عمر اشیا بر عهدهٔ Python است؛ حافظهٔ
فیزیکی، allocator و GC مخصوص زبان شبیه‌سازی نشده‌اند.

## نحو و بررسی نوع Reference

```nit
let a = 10
let b:ref[int] = ref a
b := 20
print(a)
```

خروجی این مثال مطابق PDF برابر `20` است. annotation اختیاریِ reference
به‌شکل `ref[T]` است و در پارامتر، نتیجهٔ تابع و نوع‌های تودرتو نیز
استفاده می‌شود. reference به لیست و تابع نیز تست شده است.

`ref` فقط روی متغیر تعریف‌شده معتبر است؛ literal، نتیجهٔ call، لیست
موقت یا عبارت محاسباتی پذیرفته نیست. هدف `:=` باید نوع Reference
داشته باشد و مقدار نوشته‌شده باید با نوع Cell مقصد سازگار باشد.
هدف نوشتن می‌تواند فراخوانی تابعی باشد که reference برمی‌گرداند.

نوع reference نسبت به نوع مقصد invariant است. برای مثال، reference
به لیست خالیِ فاقد annotation به‌صورت ضمنی به `ref[list[int]]` تبدیل
نمی‌شود؛ باید متغیر اصلی از ابتدا `list[int]` باشد. این قاعده مانع
ناسازگارشدن نوع Cell مشترک از راه aliasها می‌شود.

عملگر dereference جدید درخواست نشده و اضافه نشده است؛ خواندن از طریق
متغیر اصلی یا closure نگه‌دارندهٔ آن انجام می‌شود. چاپ reference مقدار
ثابت نمایشی `<reference>` دارد و آدرس Python یا RAM را افشا نمی‌کند.

## مسیر واقعی تبدیل و اجرا

```text
Source → Lexer → Parser → Surface AST → Desugaring
       → Core AST → Type Checker → Interpreter
```

parser برای sugarها گره‌های `For` و `And` می‌سازد. ماژول مستقل
`nitlang/desugar.py` آن‌ها را قبل از بررسی نوع پایین می‌آورد.
نوع‌های `CoreExpression` و `CoreStatement` شامل گره‌های sugar نیستند.
گره‌های مشترک قبلی دوباره استفاده شده‌اند و AST اولیه تغییر نمی‌کند.
تبدیل در بدنهٔ تابع و lambda، آرگومان‌ها، لیست‌ها، returnها، شرط‌ها،
assignmentها، referenceها و بلوک‌های تودرتو نیز انجام می‌شود.

Interpreter هیچ شاخهٔ اجرایی برای `For` یا `And` ندارد. اگر Surface
AST تبدیل‌نشده مستقیماً به checker یا interpreter داده شود، خطای
نیاز به Core AST گزارش می‌شود. تست ساختاری نبودِ تمام گره‌های `For`
و `And` در درخت تبدیل‌شده، وجود `While` و conditional، یکتایی نام‌های
داخلی، حفظ درخت اولیه و بی‌اثر بودن تبدیل دوبارهٔ Core را بررسی می‌کند.

## قرارداد و تبدیل for

بازه شامل start و فاقد end است و گام ثابت مثبت یک دارد. هر دو کران
باید `int` باشند و یک بار، به‌ترتیب start و end، ارزیابی می‌شوند؛ حتی
اگر بازه خالی باشد. start بزرگ‌تر یا مساوی end، صفر تکرار دارد.
شکل‌های یک‌آرگومانی، گام اختیاری و بازهٔ نزولی اضافه نشده‌اند.

ساختار تبدیل‌شده به‌صورت مفهومی چنین است؛ `$` در شناسهٔ source مجاز
نیست و این نام‌ها فقط در AST تولیدشده وجود دارند:

```text
{
    let $index:int = start
    let $end:int = end
    while $index < $end do {
        let i:int = $index
        { original body }
        $index = $index + 1
    }
}
```

نام‌های واقعی مثل `$for_index_0` و `$for_end_1` با شمارندهٔ تبدیل ساخته
می‌شوند. کاربر نمی‌تواند چنین شناسه‌ای در source بنویسد؛ در نتیجه
حتی نام‌های کاربر مثل `_for_index_0` هم تداخلی ایجاد نمی‌کنند.

متغیر حلقه در هر تکرار Cell تازه دارد، پس closureهای تکرارهای مختلف
مقدارهای مستقل همان تکرارها را حفظ می‌کنند. این متغیر بیرون حلقه در
دسترس نیست و متغیر هم‌نام بیرونی را تغییر نمی‌دهد. کران‌ها قبل از
تعریف آن، محیط بیرونی را می‌بینند. بدنه یک بلوک داخلی است و می‌تواند
متغیر حلقه را shadow کند. تغییر `i` یا نوشتن از طریق `ref i` شمارندهٔ
داخلی و پیشروی حلقه را عوض نمی‌کند. این قراردادها تست شده‌اند.

## تبدیل and و short-circuit

تبدیل عبارت دقیقاً به‌شکل زیر است:

```text
And(left, right) → ConditionalExpression(left, right, false)
```

`ConditionalExpression` یک primitive شرطی Core است: شرط bool و دو
شاخهٔ مقدارده با نوع سازگار دارد. syntax عمومیِ تازه‌ای برای آن
اضافه نشده است. checker هر دو شاخه را بررسی می‌کند و interpreter فقط
شاخهٔ انتخاب‌شده را اجرا می‌کند. بنابراین نتیجهٔ `and` باید bool باشد.

`false and (10 / 0 == 1)` بدون تقسیم بر صفر، `false` می‌شود؛ ولی
`false and 1` یا استفاده از نام تعریف‌نشده در سمت راست، پیش از شروع
اجرای برنامه رد می‌شود. تست اثر جانبی نیز نشان می‌دهد نوشتن از طریق
reference در طرف short-circuitشده انجام نمی‌شود.

تقدم `and` از مقایسه و برابری کمتر است و زنجیره‌ها از چپ گروه‌بندی
می‌شوند. فقط همین sugar بولی پیاده شده است؛ `or` اضافه نشده است.

## تست‌ها و خروجی واقعی

دستورهای زیر از ریشهٔ مخزن اجرا شدند:

```powershell
python --version
python -m unittest discover -v
python -m unittest -v
python -m nitlang examples/01_basics.nit
python -m nitlang examples/02_functions.nit
python -m nitlang examples/03_functional.nit
python -m nitlang examples/04_references.nit
python -m nitlang examples/05_desugaring.nit
git diff --check
```

نسخهٔ اجرا `Python 3.13.13` بود. مجموعه از **۸۶ به ۱۳۷ test method**
رسیده است؛ هر دو دستور unittest با **۱۳۷ تست موفق** و کد خروج صفر
پایان یافتند. موارد جدولیِ `subTest` در شمارش test method جدا شمرده
نشده‌اند. تمام تست‌های فازهای قبل نیز در اجرای کامل حضور دارند.

تست‌های جدید در `test_memory.py`، `test_references.py`،
`test_desugar.py` و بخش‌های افزودهٔ `test_lexer.py` و `test_cli.py`
هستند. علاوه بر خروجی درست، خطاهای نوع قبل از هرگونه خروجی، ترتیب
ارزیابی، بازهٔ خالی، کران منفی، حلقهٔ تودرتو، scope، closure، aliasing
و ساختار Core AST بررسی شده‌اند.

خروجی واقعی نمونه‌های قبلی بدون تغییر باقی ماند:

| فایل | خطوط خروجی به‌ترتیب |
| --- | --- |
| `01_basics.nit` | `70` |
| `02_functions.nit` | `30`، `functions are ready`، `120`، `1` |
| `03_functional.nit` | `10`، `8`، `5`، `13`، `[2, 4, 6, 8]`، `[]` |

خروجی `examples/04_references.nit`:

```text
20
30
40
30
99
```

خروجی `examples/05_desugaring.nit`:

```text
0
1
2
3
4
false
true
9
```

هر پنج نمونه با کد خروج صفر و stderr خالی اجرا شدند. خروجی‌ها از
پیاده‌سازی واقعی زبان به دست آمده‌اند؛ در interpreter hard-code
نشده‌اند. بررسی whitespace نیز موفق است؛ هشدار تنظیم LF/CRLF مخزن
به‌معنای خطای whitespace نیست.

## فایل‌ها و کامیت‌ها

- `nitlang/memory.py`: Cell و مقدار Reference.
- `nitlang/environment.py`: نگاشت نام به Cell، assignment پایدار و capture.
- `nitlang/nodes.py`: گره‌های reference، گره‌های Surface و conditional Core.
- `nitlang/lexer.py` و `parser.py`: syntax فاز سوم و تقدم `and`.
- `nitlang/desugar.py`: تنها محل تبدیل دو sugar.
- `nitlang/checker.py`: نوع reference، نوشتن در Cell و conditional Core.
- `nitlang/interpreter.py`: اجرای primitiveهای حافظه و conditional Core.
- `nitlang/__main__.py`: قرارگرفتن desugaring پیش از checker.
- `tests/support.py`: مسیر مشترک تبدیل، بررسی و اجرا برای تست‌های فاز سوم.
- نمونه‌ها، تست‌ها، `README.md`، `language-spec.md` و همین گزارش.

هر بخش پس از تست در کامیت مستقل ثبت شد:

| شناسه | پیام |
| --- | --- |
| `66be73f` | `refactor: introduce memory cells for lexical bindings` |
| `21c0c8c` | `feat: implement typed references and mutation` |
| `c834bf8` | `feat: desugar range for loops into core statements` |
| `c81d5f3` | `feat: desugar boolean and into core conditionals` |
| `cdc3003` | `test: cover memory and desugaring integration with examples` |

مستندات با پیام `docs: document phase three memory and desugaring`
در کامیت مستقل ثبت می‌شوند؛ شناسهٔ آن با `git log -1 --oneline`
قابل مشاهده است. push، تغییر remote، تغییر شاخه یا بازنویسی تاریخچه
انجام نشده است.

## محدودیت‌ها

- فقط دو sugar درخواست‌شده وجود دارند؛ range گام اختیاری، iterable
  عمومی، `break` و `continue` ندارد.
- pointer arithmetic، آدرس RAM، dereference جدید، allocator و GC
  مخصوص زبان اضافه نشده‌اند. مقایسهٔ referenceها پشتیبانی نمی‌شود.
- primitive بودن لیست‌ها تغییر نکرده است: indexing و تغییر عنصر
  ندارند؛ با reference می‌توان کل مقدار لیستِ یک متغیر را جایگزین کرد.
- قواعد قبلی استنتاج ساختاری نوع، annotation اجباری برای نتیجهٔ
  recursion، نبود forward reference و تحلیل محافظه‌کارانهٔ return
  برقرارند. حلقهٔ for به‌تنهایی تضمینِ return نیست.
- وابستگی ثالث جدیدی به زبان یا تست‌ها اضافه نشده است؛ runtime و
  unittest همچنان فقط از کتابخانهٔ استاندارد Python استفاده می‌کنند.
- class، inheritance و امکانات فاز چهارم پیاده‌سازی نشده‌اند.
