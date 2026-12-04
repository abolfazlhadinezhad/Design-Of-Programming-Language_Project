# گزارش فاز چهارم NITLang: OOP و Exception Handling

تاریخ بررسی: ۲۰۲۶-۱۲-۰۴ — محیط اجرا: Windows، Python 3.13.13.

## بررسی اولیه و محدوده

پیش از تغییر، `AGENTS.md`، مشخصات زبان، کد فازهای قبل، وضعیت Git و
تاریخچه بررسی شدند. صفحات ۹ تا ۱۱ `docs/PROJECT.pdf` مرجع قابلیت‌های
این فاز بودند: جدول بررسی نوع و Point در صفحهٔ ۹، وراثت و dispatch در
صفحهٔ ۱۰، و try/catch/throw و ارزیابی eager در صفحات ۱۰ و ۱۱.
هر ۱۳۷ تست قبلی پیش از شروع موفق بود.

با درخواست صریح این فاز، exception همراه OOP پیاده‌سازی شد، هرچند در
نقشهٔ راه عمومی مرحلهٔ جداگانه‌ای دارد. هیچ VM، bytecode یا extension
اضافه نشد. معماری parser، desugaring، checker و interpreter حفظ شد.
تغییر قبلی `AGENTS.md` و فایل‌ها/پوشه‌های ثبت‌نشدهٔ `docs/PROJECT.pdf`
و `font/` دست‌کاری یا وارد کامیت‌های این فاز نشده‌اند.

## جدول وضعیت واقعی Interpreter

| قابلیت | وضعیت واقعی |
| --- | --- |
| `int`، `bool`، `string` | پیاده‌شده؛ bool از int متمایز است |
| محاسبات، مقایسه و چاپ | پیاده‌شده؛ تقسیم بر صفر خطای کنترل‌شده دارد |
| متغیر، assignment و lexical scope | پیاده‌شده؛ shadowing و استقلال scope تست شده‌اند |
| `if` و `while` | پیاده‌شده؛ شرط باید bool باشد |
| تابع، پارامتر، call و return | پیاده‌شده؛ تعداد، نوع و مسیر خروج بررسی می‌شوند |
| recursion | پیاده‌شده؛ نیازمند annotation نتیجه در موارد بازگشتی |
| eager / call-by-value | پیاده‌شده؛ callee و سپس آرگومان‌ها از چپ به راست |
| lambda، تابع به‌عنوان مقدار و closure | پیاده‌شده؛ حفظ اتصال lexical و Cell زنده |
| list و map | پیاده‌شده؛ عناصر سازگار و callback تک‌پارامتری |
| Cell، reference و mutation | پیاده‌شده؛ aliasing و invariant بودن نوع reference |
| `for ... in range(...)` | تبدیل واقعی به Core؛ کران‌ها یک بار و بازه end-exclusive |
| `and` | تبدیل واقعی به conditional Core با short-circuit |
| class و object | پیاده‌شده؛ کلاس‌های top-level و وضعیت مستقل هر new |
| فیلد، خواندن و نوشتن | پیاده‌شده؛ خواندن قبل از مقداردهی Runtime Error کنترل‌شده |
| `new` و `init` | پیاده‌شده؛ کنترل تعداد و نوع آرگومان‌ها پیش از اجرا |
| `this` و method | پیاده‌شده؛ method یک تابع متصل به receiver است |
| وراثت تکی و اعضای ارث‌رسیده | پیاده‌شده؛ والد باید قبلاً تعریف شده باشد |
| overriding | پیاده‌شده؛ امضای کامل متد معمولی باید حفظ شود |
| polymorphism و dispatch پویا | پیاده‌شده؛ انتخاب method از کلاس واقعی object |
| `try`، `catch` و `throw` | پیاده‌شده؛ payload فقط string و handler نزدیک‌تر |
| exception بدون handler | Runtime Error کنترل‌شده با محل throw و بدون traceback |
| بررسی ایستای نوع | مرحلهٔ واقعی قبل از اجرا، برای کل برنامه |
| VM و bytecode | پیاده‌سازی نشده؛ خارج از محدودهٔ این درخواست |
| metaclass، interface، multiple inheritance و finally | اضافه نشده؛ خارج از محدوده |

## مدل سادهٔ OOP

checker برای هر کلاس یک `ClassType` اسمی نگه می‌دارد: نام، والد، نوع
فیلدها و امضای متدها. نوع object بر اساس نام/هویت همان کلاس مشخص
می‌شود، نه صرفاً یکسان‌بودن فهرست فیلدها.

runtime یک `ClassValue` با نام، نام فیلدها و جدول methodها می‌سازد.
هنگام تعریف فرزند، فیلدها و methodهای والد کپی و overrideها جایگزین
می‌شوند. این کپی برای تعریف کلاس است؛ هنگام هر `new`، Cellهای فیلدها
تازه ساخته می‌شوند. بنابراین دو object حاصل از دو new مستقل‌اند، ولی
`let q = p` مقدار handle همان object را کپی می‌کند و وضعیت مشترک است.

هر `Instance` به کلاس واقعی خود و جدول Cellهای فیلدهایش اشاره دارد.
خواندن `p.method` یک `FunctionValue` می‌دهد که receiver را به نام
`this` در محیط محلی نگه می‌دارد و محیط lexical زمان تعریف method را
نیز حفظ می‌کند. method جداشده از object همچنان همان receiver را دارد؛
closure برگشتی از method نیز می‌تواند `this` را نگه دارد.

در نتیجه، برای `let animal:Animal = new Dog()` بررسی ایستا اعضای
Animal را مجاز می‌داند، ولی اجرا از جدول واقعی Dog متد `speak` را
انتخاب می‌کند. فراخوانی متد overrideشده از بدنهٔ متد ارث‌رسیده نیز
همین رفتار پویا را دارد و جداگانه تست شده است.

## قراردادهای field، constructor و inheritance

- کلاس‌ها فقط در سطح بالای برنامه تعریف می‌شوند و باید پیش از استفاده
  تعریف شده باشند. namespace نام کلاس‌ها برای نوع و new مستقل از
  متغیرهای معمولی است؛ خود کلاس مقدار first-class زبان نیست.
- فیلد به‌شکل `let x:int` و بدون initializer در تعریف کلاس است. هر
  فیلد با یک marker خصوصیِ «مقداردهی‌نشده» شروع می‌شود. خواندن آن، حتی
  از طریق متد، خطای Runtime کنترل‌شده می‌دهد. تحلیل static definite
  initialization پیاده نشده است.
- `init` همیشه void است و فقط از راه new فراخوانی می‌شود. کلاس بدون
  init یا initializer ارث‌رسیده، initializer پیش‌فرضِ بدون آرگومان دارد
  که صرفاً فیلدها را تخصیص می‌دهد.
- اگر فرزند init نداشته باشد، نزدیک‌ترین initializer والد را به ارث
  می‌برد. init خود فرزند جایگزین والد است، می‌تواند پارامترهای متفاوتی
  داشته باشد و والد خودکار اجرا نمی‌شود. فرزند می‌تواند فیلدهای والد
  را با `this.field = ...` مقداردهی کند. syntax مربوط به super نداریم.
- فیلد ارث‌رسیده قابل تعریف مجدد نیست. field و method نمی‌توانند جای
  یکدیگر را بگیرند. override متد معمولی باید نوع و تعداد پارامترها و
  نوع نتیجه را دقیقاً حفظ کند. constructor از این برابری امضا مستثناست.
- والد باید یک کلاس متفاوت و قبلاً تعریف‌شده باشد. والد نامعلوم، خود
  کلاس و چرخه‌های متکی به forward declaration پیش از اجرا رد می‌شوند؛
  چرخه‌ای وارد مدل runtime نمی‌شود.
- object فرزند در محل انتظار والد قابل استفاده است؛ برعکس آن مجاز
  نیست. این سازگاری برای assignment، آرگومان، return، field و عناصر
  list بررسی می‌شود. `ref[Child]` به `ref[Parent]` تبدیل نمی‌شود؛ ولی
  در Cell ازقبل‌نوع‌دارِ Parent می‌توان از طریق reference یک Child نوشت.

## Exceptionها و جریان کنترل

`throw` تنها string می‌پذیرد. سیگنال داخلی `_ThrownSignal` payload و
محل throw را حمل می‌کند و از بلوک‌ها، حلقه‌ها، تابع‌ها و متدها عبور
می‌کند تا نزدیک‌ترین try فعال آن را بگیرد. پس از throw، ادامهٔ همان
مسیر اجرا نمی‌شود. throw در handler به handler بیرونی منتقل می‌شود.

`catch e` یک scope محلی تازه با متغیر string به نام e دارد. متغیرهای
داخلی try در آن در دسترس نیستند. e می‌تواند متغیر بیرونی را shadow
کند و closure می‌تواند اتصال آن را بعداً حفظ کند.

`_ThrownSignal` با `_ReturnSignal` فرق دارد؛ handler هرگز return را
نمی‌گیرد. همچنین فقط throw صریح زبان را می‌گیرد، نه تقسیم بر صفر،
فیلد مقداردهی‌نشده یا exception داخلی Python. خطاهای معمول runtime
همچنان در CLI به‌شکل کنترل‌شده گزارش می‌شوند. exception بدون handler
به Runtime Error با متن payload تبدیل می‌شود و traceback خصوصی
Python نشان داده نمی‌شود.

اثرهای حافظه‌ای پیش از throw برگشت داده نمی‌شوند. constructor، method
و callback مربوط به map نیز می‌توانند throw کنند. مسیر تابع مقدارده
می‌تواند به‌جای return با throw خاتمه یابد. تحلیل خروج برای try/catch
محافظه‌کار است و برای اثبات خروج کلی، هر دو مسیر را بررسی می‌کند.

## جدول بررسی نوع صفحهٔ ۹ و تکمیل این فاز

همهٔ موارد زیر پیش از شروع Interpreter بررسی می‌شوند، نه با اجرای
آزمایشی کد و نه صرفاً با runtime check:

| مورد | بررسی واقعی |
| --- | --- |
| Variable Assignment | سازگاری مقدار، نوع ثابت متغیر و نام تعریف‌شده |
| Arithmetic | عملوندهای int |
| Comparison | ترتیب برای int و برابری برای primitiveهای هم‌نوع |
| Function Arguments | تعداد و سازگاری نوع |
| Function Return | نوع نتیجه، مسیرهای return/throw و void |
| Condition | bool بودن if، while و conditional Core |
| Lists | سازگاری ساختاری عناصر، لیست خالی و جد مشترک objectها |
| Method Calls | وجود عضو، تعداد و نوع آرگومان‌ها و نتیجه |
| Constructor Arguments | امضای init واقعی یا ارث‌رسیده |
| Field Assignments | وجود فیلد و سازگاری نوع مقدار |
| Object Compatibility | زیرنوع اسمیِ فرزند به والد؛ منع تبدیل معکوس |
| References | نوع مقصد، مقدار نوشته‌شده و جلوگیری از تبدیل unsafe reference |
| Inheritance / Override | والد معتبر، منع تضاد اعضا و برابری امضای override |
| Throw / Catch | payload رشته‌ای و binding محلیِ رشته‌ای handler |

تست‌های CLI برنامه‌ها را با `print("start")` شروع می‌کنند و سپس
خطاهای مختلف constructor، method، field، override، object و throw
را قرار می‌دهند. در تمام موارد نامعتبر، stdout خالی است و Type Error
قبل از هر اجرا گزارش می‌شود.

## دستورهای اجرا و خروجی‌های واقعی

از ریشهٔ مخزن اجرا شد:

```powershell
python --version
python -m unittest discover -v
python -m unittest -v
python -m nitlang examples/01_basics.nit
python -m nitlang examples/02_functions.nit
python -m nitlang examples/03_functional.nit
python -m nitlang examples/04_references.nit
python -m nitlang examples/05_desugaring.nit
python -m nitlang examples/06_objects.nit
python -m nitlang examples/07_inheritance.nit
python -m nitlang examples/08_exceptions.nit
git diff --check
```

نسخهٔ واقعی Python برابر `3.13.13` بود. هر دو دستور unittest با
**۱۸۸ تست موفق** و کد خروج صفر پایان یافتند؛ یعنی ۵۱ test method
جدید علاوه بر ۱۳۷ تست قبلی. subTestهای جدولی جداگانه در این عدد
شمرده نشده‌اند. بررسی whitespace نیز موفق بود.

| فایل نمونه | خطوط واقعی خروجی به‌ترتیب |
| --- | --- |
| `01_basics.nit` | `70` |
| `02_functions.nit` | `30`، `functions are ready`، `120`، `1` |
| `03_functional.nit` | `10`، `8`، `5`، `13`، `[2, 4, 6, 8]`، `[]` |
| `04_references.nit` | `20`، `30`، `40`، `30`، `99` |
| `05_desugaring.nit` | `0`، `1`، `2`، `3`، `4`، `false`، `true`، `9` |
| `06_objects.nit` | `3`، `4` |
| `07_inheritance.nit` | `Woof` |
| `08_exceptions.nit` | `invalid value` |

هر هشت فایل با کد خروج صفر و stderr خالی اجرا شدند. سه نمونهٔ جدید
مثال‌های مرتبط PDF را با Interpreter واقعی اجرا می‌کنند: Point،
Animal/Dog و riskyOperation. تست‌های مستقل با کلاس‌های Counter،
Holder، Flag، Base/Middle/Leaf، داده‌های متفاوت، recursion متد،
closure، reference، map و exception تودرتو نیز رفتار عمومی را بررسی
می‌کنند. هیچ خروجی در پیاده‌سازی زبان hard-code نشده است.

## فایل‌ها و کامیت‌ها

کدهای تغییرکرده: `nitlang/nodes.py`، `lexer.py`، `parser.py`،
`desugar.py`، `checker.py` و `interpreter.py`. مدل Cell و Environment
فاز سوم بدون بازنویسی دوباره استفاده شده است.

تست‌های جدید در `tests/test_objects.py`، `test_inheritance.py` و
`test_exceptions.py` قرار دارند؛ تست‌های CLI و lexer نیز گسترش
یافته‌اند. سه نمونهٔ `06_objects.nit`، `07_inheritance.nit` و
`08_exceptions.nit` اضافه شدند. README و language-spec به‌روز شدند.

هر بخش پس از تست در کامیت مستقل ثبت شد:

| شناسه | پیام |
| --- | --- |
| `86d2775` | `feat: implement classes constructors and bound methods` |
| `443d9fc` | `feat: support single inheritance and dynamic dispatch` |
| `b6e2b23` | `feat: implement string exceptions with try catch and throw` |
| `2551a5e` | `test: validate object typing exceptions and PDF examples` |

مستندات نهایی با پیام `docs: document phase four interpreter capabilities`
در کامیت مستقل ثبت می‌شوند؛ شناسهٔ آن با `git log -1 --oneline`
قابل مشاهده است. push، تغییر remote، تغییر شاخه و بازنویسی تاریخچه
انجام نشده است.

## محدودیت‌ها و موارد باقی‌مانده

- کلاس‌ها top-level و به‌ترتیب تعریف هستند. کلاس محلی، forward class،
  multiple inheritance، super، metaclass و interface نداریم.
- فیلد initializer در محل اعلان ندارد و تشخیص استفاده پیش از مقداردهی
  در runtime است؛ automatic default و تحلیل definite assignment نداریم.
- methodهای recursive یا forward که نتیجه‌شان هنوز استنتاج نشده،
  annotation خروجی لازم دارند. امضای override دقیق است؛ covariance
  نتیجه و variance پارامتر پشتیبانی نمی‌شوند.
- payload exception فقط string است. finally، checked exception و
  exception hierarchy اضافه نشده‌اند. catch فقط throw صریح را می‌گیرد.
- قواعد سادهٔ قبلی برای list، reference، استنتاج ساختاری نوع و تحلیل
  محافظه‌کارانهٔ return برقرارند؛ `ref` فقط نام متغیر می‌گیرد، نه field.
- VM، bytecode و قابلیت‌های پیشرفتهٔ اضافه در این فاز پیاده نشده‌اند.
  وابستگی ثالث جدیدی به runtime یا تست‌ها اضافه نشده است.
