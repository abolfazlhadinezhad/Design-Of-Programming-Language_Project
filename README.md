# NITLang | پروژهٔ درس طراحی زبان‌های برنامه‌سازی

NITLang یک زبان آموزشی است که فایل‌های متنی با پسوند .nit را می‌خواند، ساختار و نوع آن‌ها را بررسی می‌کند و سپس برنامه را اجرا می‌کند. مفسر درختی رفتار زبان کامل را پوشش می‌دهد. ماشین مجازی پشته‌ای زیرمجموعهٔ بایت‌کد را برای مقادیر پایه، متغیرها، عملگرها، چاپ، شرط و حلقه اجرا می‌کند. هر دو مسیر از تحلیل واژگانی و نحوی، تبدیل AST و بررسی ایستای نوع مشترک استفاده می‌کنند.

**مستندات تحویل** — [گزارش فارسی پروژه](docs/report.pdf) · [مستند دو افزونه](docs/extensions.md) · [مشارکت اعضا](CONTRIBUTIONS.md) · [جدول تطبیق پیاده‌سازی با الزامات](docs/requirements-checklist.md) · [مشخصات زبان](docs/language-spec.md)

## اعضای گروه

| نام و شماره دانشجویی | مسئولیت اصلی |
| --- | --- |
| ابولفضل هادی نژاد کریمی — `40230212090` | Lexer، Parser، AST، Desugaring و Type Checker |
| یاسین واحدیان — `40230112131` | Environment، Memory، Interpreter، Compiler، Bytecode و VM |

تقسیم دقیق فایل‌ها و مرز مشترک دو بخش در [CONTRIBUTIONS.md](CONTRIBUTIONS.md) آمده است. دو افزونهٔ انتخاب‌شده Pattern Matching و Lazy Evaluation هستند.

## فهرست

- [شروع سریع](#quick-start)
- [نمونه‌های اجرا و ثبت ترمینال](#examples)
- [معماری و مسیر اجرا](#architecture)
- [مشاهدهٔ مرحله‌به‌مرحله از ترمینال](#stages)
- [دو افزونهٔ پیشرفته](#extensions)
- [رفتار زبان](#language)
- [ماشین مجازی و بایت‌کد](#vm)
- [معناشناسی و منطق هور](#semantics)
- [آزمون‌ها و پوشش مثال‌ها](#tests)
- [ساختار مخزن و محدودیت‌ها](#repository)

<a id="quick-start"></a>

## شروع سریع

Python 3.11 یا جدیدتر کافی است. خود زبان و تست‌ها فقط از کتابخانهٔ استاندارد Python استفاده می‌کنند. پس از استخراج بستهٔ ZIP، فرمان‌ها را از ریشهٔ پروژه اجرا کنید. در ویندوز، در صورت نیاز می‌توانید به‌جای python از py -3 استفاده کنید.

~~~powershell
python --version
python -m nitlang --help
python -m nitlang examples/01_basics.nit
python -m nitlang examples/09_vm.nit --vm
python -m nitlang examples/10_vm_trace.nit --bytecode
python -m unittest discover -v
~~~

| فرمان | رفتار |
| --- | --- |
| `python -m nitlang FILE.nit` | اجرای AST هسته با مفسر درختی |
| `python -m nitlang FILE.nit --vm` | کامپایل AST هسته به بایت‌کد و اجرای آن |
| `python -m nitlang FILE.nit --bytecode` | چاپ بایت‌کد بدون اجرای برنامه |
| `python -m nitlang FILE.nit --lexer` | نمایش توکن‌ها و توقف پس از تحلیل واژگانی |
| `python -m nitlang FILE.nit --parser` | نمایش AST سطحی و توقف پس از تحلیل نحوی |
| `python -m nitlang FILE.nit --desugar` | نمایش AST هسته پس از تبدیل نحو |
| `python -m nitlang FILE.nit --checker` | اعلام موفقیت بررسی ایستا و نوع نام‌های سراسری |
| `python -m nitlang FILE.nit --vm-trace` | اجرای VM و نمایش دستورهای طی‌شده و پشته پیش از هر دستور |
| `python -m unittest discover -v` | اجرای همهٔ تست‌ها با گزارش جزئیات |

در هر فرمان تنها یک حالت انتخاب کنید. ورودی زبان یک **فایل UTF-8** است و print نتیجه را در خروجی استاندارد می‌نویسد. در خطاهای زبان، پیام روی stderr چاپ می‌شود و کد خروج غیرصفر است. جزئیات CLI، نحو و نوع‌ها در [مشخصات زبان](docs/language-spec.md) آمده است.

<a id="examples"></a>

## نمونه‌های اجرا و ثبت ترمینال

تصویرهای این بخش از متن فایل‌ها و خروجی واقعی دستورهای اجراشده رندر شده‌اند. سطرهای سبز دستورها و متن روشن خروجی برنامه را نشان می‌دهند. در تصویر آزمون‌ها، سطرهای پیشرفت برای خوانایی خلاصه شده‌اند. از [خروجی‌های متنی](docs/figures/examples-output.txt) می‌توانید متن کامل نمونه‌های ثبت‌شده را بررسی کنید.

### از ورودی تا خروجی

ورودی [01_basics.nit](examples/01_basics.nit) عبارت print(10 + 20 * 3) است. چون parser ضرب را داخل زیر‌درخت عملوند سمت راست جمع قرار می‌دهد، مفسر ابتدا ۲۰ × ۳ و سپس ۱۰ + ۶۰ را حساب می‌کند.

![متن برنامهٔ 01_basics.nit و خروجی واقعی 70](docs/figures/demo/01-basics.png)

### تابع، بازگشت، closure و map

در [02_functions.nit](examples/02_functions.nit) مقدار fact(5) برابر ۱۲۰ است. در [03_functional.nit](examples/03_functional.nit) دو فراخوانی سازنده، محیط‌های مستقل می‌سازند. addTwo(3) مقدار ۵ و addTen(3) مقدار ۱۳ را برمی‌گرداند. map یک لامبدا را روی چهار عضو فهرست اعمال می‌کند و [2, 4, 6, 8] می‌سازد.

![خروجی واقعی برنامه‌های تابعی و map](docs/figures/demo/02-functional.png)

### مرجع، حلقهٔ بازه‌ای و ارزیابی اتصال‌کوتاه

در [04_references.nit](examples/04_references.nit) تغییر از مسیر b یا alias روی همان سلول a اثر می‌گذارد. متغیر copy مقدار عددی خود را حفظ می‌کند. در [05_desugaring.nit](examples/05_desugaring.nit) بازهٔ ۰ تا ۵ اعداد ۰ تا ۴ را چاپ می‌کند. در false and (10 / 0 == 1) مقدار سمت چپ false است و سمت راست اجرا نمی‌شود.

![نتیجهٔ واقعی نمونه‌های مرجع و تبدیل‌های نحوی](docs/figures/demo/03-reference.png)

### شیء، وراثت و استثنا

در [06_objects.nit](examples/06_objects.nit) متد move مختصات نمونهٔ Point را به ۳ و ۴ تغییر می‌دهد. در [07_inheritance.nit](examples/07_inheritance.nit) متغیر از نوع Animal و شیء در حال اجرا از کلاس Dog است، بنابراین متد Dog با خروجی Woof اجرا می‌شود. در [08_exceptions.nit](examples/08_exceptions.nit) catch پیام invalid value را از throw می‌گیرد و چاپ می‌کند.

![خروجی واقعی برنامه‌های شیءگرایی و استثنا](docs/figures/demo/04-objects.png)

### تطبیق الگو

در [11_match.nit](examples/11_match.nit)، مقدار x برابر ۲ است و شاخهٔ 2 → "two" انتخاب می‌شود. شاخهٔ پایانی _ حالت پیش‌فرض را پوشش می‌دهد.

![ورودی match و خروجی واقعی two](docs/figures/demo/05-match.png)

### دموی ترکیبی

[12_integration.nit](examples/12_integration.nit) چند قابلیت را در یک اجرای واقعی کنار هم می‌آورد. یک closure از راه مرجع، وضعیت مشترک را در سه فراخوانی map تغییر می‌دهد. در ادامه، حلقه متد بازنویسی‌شده را فراخوانی می‌کند، catch پیام آرگومان منفی را می‌گیرد و map دوم برچسب‌های match را برمی‌گرداند.

![خروجی واقعی اجرای دموی ترکیبی](docs/figures/demo/09-integration.png)

<a id="architecture"></a>

## معماری و مسیر اجرا

![نمودار مسیر تحلیل، تبدیل و اجرای NITLang](docs/figures/01_architecture.svg)

1. [نقطهٔ ورود CLI](nitlang/__main__.py) فایل را می‌خواند و مراحل مشترک را راه می‌اندازد.
2. [Lexer](nitlang/lexer.py) ورودی را به توکن‌هایی با شمارهٔ سطر و ستون می‌شکند.
3. [Parser](nitlang/parser.py) با پایین‌روی بازگشتی ساختار برنامه و تقدم عملگرها را در [AST سطحی](nitlang/nodes.py) ثبت می‌کند.
4. [Desugarer](nitlang/desugar.py) for و and را با سازه‌های هسته بیان می‌کند.
5. [Type Checker](nitlang/checker.py) پیش از اجرا نوع عبارت‌ها، آرگومان‌ها، return، میدان‌ها و سازگاری وراثت را بررسی می‌کند.
6. [Interpreter](nitlang/interpreter.py) AST هسته را با محیط‌های lexical و سلول‌های متغیر می‌پیماید. در مسیر VM، [Compiler](nitlang/compiler.py) دستورها را تولید می‌کند و [VM](nitlang/vm.py) آن‌ها را با شمارندهٔ برنامه و پشته اجرا می‌کند.

<a id="stages"></a>

## مشاهدهٔ مرحله‌به‌مرحله از ترمینال

در زمان ارائه یا عیب‌یابی می‌توان خروجی هر مرحله را به تنهایی مشاهده کرد. در همهٔ فرمان‌های زیر از فایل [10_vm_trace.nit](examples/10_vm_trace.nit) استفاده شده است. این برنامه `let x = 2` و `print(x + 3)` را دارد. تصاویر از stdout واقعی فرمان‌ها تولید شده‌اند.

### Lexer

`--lexer` (معادل `--tokens`) نوع توکن، مکان سطر و ستون، متن و مقدار را نمایش می‌دهد. توکن EOF انتهای فایل را مشخص می‌کند. Parser در این حالت اجرا نمی‌شود.

![خروجی واقعی Lexer](docs/figures/demo/11-lexer.png)

### Parser / Surface AST

`--parser` (معادل `--ast`) گره‌های `Let` و `Print` و زیر‌درخت `Binary` را با موقعیت متن نشان می‌دهد. AST سطحی برای مشاهدهٔ تقدم عملگر و سازه‌هایی مانند For و And مناسب است.

![خروجی واقعی Parser](docs/figures/demo/12-parser.png)

### Desugaring / Core AST

`--desugar` (معادل `--core-ast`) AST را پس از تبدیل سازه‌های نحوی نمایش می‌دهد. نمونهٔ کوچک فوق سازهٔ sugar ندارد و ساختار آن یکسان است؛ فایل `examples/05_desugaring.nit` تفاوت For و And با While و ConditionalExpression را آشکار می‌کند.

![خروجی واقعی Desugarer](docs/figures/demo/13-core.png)

### Type Checker

`--checker` (معادل `--check`) بررسی کل AST را انجام می‌دهد و در صورت موفقیت، type bindingهای سراسری و کلاس‌ها را نشان می‌دهد. برای برنامهٔ نمونه، x از نوع int است. در صورت خطا، پیام معمول Type Error و موقعیت آن چاپ می‌شود. هیچ دستور زبانی در این مرحله اجرا نمی‌شود.

![خروجی واقعی Type Checker](docs/figures/demo/14-checker.png)

### Compiler / Bytecode

`--bytecode` پس از بررسی نوع، listing دستورها و آدرس صفرمبنا را چاپ می‌کند. دستورها هنوز اجرا نشده‌اند.

![خروجی واقعی Compiler](docs/figures/demo/15-bytecode.png)

### VM Trace

`--vm-trace` VM را واقعاً اجرا می‌کند و PC، opcode، operand و محتویات پشته پیش از هر دستور را ثبت می‌کند. خروجی عادی print در این حالت حذف شده است؛ مقدار ۵ در سطر PRINT روی پشته دیده می‌شود. خطای زمان اجرا همچنان stderr و کد خروج ۱ دارد.

![Trace واقعی ماشین مجازی](docs/figures/demo/16-vm-trace.png)

### اجرای معمول Interpreter و VM

فرمان بدون پرچم مفسر را اجرا می‌کند. حالت `--vm` همان برنامهٔ قابل پشتیبانی را روی ماشین مجازی اجرا می‌کند. در هر دو حالت فقط نتیجهٔ `5` روی stdout نوشته می‌شود.

![خروجی مفسر](docs/figures/demo/19-interpreter.png)

![خروجی VM](docs/figures/demo/17-vm.png)

<a id="extensions"></a>

## دو افزونهٔ پیشرفته

### Pattern Matching

عبارت `match` یک subject را یک بار محاسبه و الگوی literal را به ترتیب بررسی می‌کند. شرط وجود `_` نهایی تضمین می‌کند همیشه یک شاخه وجود دارد. همهٔ نتیجه‌ها در checker بررسی می‌شوند و فقط شاخهٔ منتخب در interpreter ارزیابی می‌شود.

### Lazy Evaluation

سازهٔ `lazy(e)` ارزیابی عبارت e را به تعویق می‌اندازد و از نوع `lazy[T]` است. `force(...)` در اولین درخواست مقدار T را در محیط تعریف محاسبه می‌کند؛ forceهای بعدی نتیجهٔ ذخیره‌شده را می‌خوانند. نمونهٔ زیر از [18_lazy.nit](examples/18_lazy.nit) است.

~~~nit
let calls = 0
func calculate(n:int):int = {
    calls = calls + 1
    return n * 2
}
let unused = lazy(10 / 0)
let delayed:lazy[int] = lazy(calculate(21))
print(calls)
print(force(delayed))
print(force(delayed))
print(calls)
~~~

![خروجی واقعی Lazy Evaluation](docs/figures/demo/18-lazy.png)

شمارنده ابتدا صفر است و تابع فقط یک بار محاسبه می‌شود. `unused` هیچ‌وقت force نشده است. فراخوانی‌های معمولی زبان eager باقی می‌مانند. هر دو افزونه در مفسر درختی پشتیبانی می‌شوند. شرح قواعد، فایل‌ها و تست‌های مستقل در [مستند افزونه‌ها](docs/extensions.md) آمده است.

<a id="language"></a>

## رفتار زبان

| موضوع | رفتار پیاده‌سازی | فایل برای پیگیری |
| --- | --- | --- |
| نوع‌ها و عملگرها | int، bool، string. ابتدا ضرب و تقسیم، سپس جمع و تفریق، سپس مقایسه، برابری و and. تقسیم صحیح به سمت صفر گرد می‌شود. | [Parser](nitlang/parser.py)، [Checker](nitlang/checker.py) |
| محدوده و کنترل | let تعریف تازه می‌سازد. انتساب نزدیک‌ترین نام را تغییر می‌دهد. بلوک داخلی می‌تواند نام همسان تعریف کند. شرط if و while باید bool باشد. | [Environment](nitlang/environment.py)، [نمودار محیط](docs/figures/02_environment.svg) |
| تابع و بازگشت | پارامترها اعلان نوع دارند. Checker نوع و تعداد آرگومان‌ها را کنترل می‌کند. استنتاج سادهٔ نوع بازگشتی در موارد قابل تعیین انجام می‌شود. برای بازگشت بازگشتی، اعلان صریح انتخاب مطمئن است. | [نمونهٔ تابع](examples/02_functions.nit) |
| Closure و لیست | تابع مقدار درجه‌اول است. closure اتصال به سلول‌های محیط تعریف را نگه می‌دارد. لیست همگن است و map نتیجه‌ای به ترتیب اعضای ورودی می‌سازد. | [نمودار closure](docs/figures/03_closure.svg) |
| حافظه و مرجع | نام a به یک Cell متصل است. ref a مقدارِ مرجعی به آن سلول می‌سازد. b := 20 مقصد مرجع را به‌روز می‌کند. | [مدل حافظه](nitlang/memory.py)، [نمودار](docs/figures/04_memory.svg) |
| تبدیل سطح به هسته | for دو کران را یک بار می‌خواند و با while و شمارندهٔ داخلی اجرا می‌شود. هر تکرار اتصال محلی تازه دارد. and با عبارت شرطی به ارزیابی اتصال‌کوتاه تبدیل می‌شود. | [نمودار تبدیل](docs/figures/05_desugaring.svg) |
| شیءگرایی | new برای هر شیء سلول‌های میدان جداگانه می‌سازد. init مقداردهی می‌کند. فرزند یک والد دارد و پیاده‌سازی متد هنگام اجرا از کلاس واقعی گیرنده انتخاب می‌شود. | [نمودار dispatch](docs/figures/06_dispatch.svg) |
| استثنا | throw یک string می‌فرستد و catch آن را در محدودهٔ handler می‌گیرد. خطاهای داخلی اجرا مانند تقسیم بر صفر دستهٔ Runtime Error خود را دارند. | [نمونهٔ استثنا](examples/08_exceptions.nit) |
| ارزیابی تابع | آرگومان‌ها از چپ به راست و پیش از ورود به بدنه ارزیابی می‌شوند. هر آرگومان در سلول پارامتر تازه قرار می‌گیرد. عبور مقدار مرجع اجازه می‌دهد همان مقصد مشترک تغییر کند. | [قاعدهٔ فراخوانی](docs/formal-semantics.md) |
| افزونهٔ Pattern Matching | subject یک بار ارزیابی می‌شود. اولین الگوی هم‌نوع و هم‌مقدار اجرا می‌شود. وجود یک _ در انتها الزامی و نوع نتیجهٔ همهٔ شاخه‌ها بررسی می‌شود. | [نمونهٔ match](examples/11_match.nit) |
| افزونهٔ Lazy Evaluation | `lazy(e)` مقدار معوق و `force` مقدار محاسبه‌شده را می‌دهد. نتیجهٔ موفق اولین force در thunk ذخیره می‌شود. | [نمونهٔ lazy](examples/18_lazy.nit) |

### خطاها و بررسی ایستا

Syntax Error برای دستور نامعتبر، Type Error برای ناسازگاری نوع یا نام نامعتبر، Runtime Error برای خطای کنترل‌شدهٔ زمان اجرا و Unsupported Feature برای قابلیت خارج از VM گزارش می‌شوند. Checker کل برنامه را پیش از شروع اجرای print بررسی می‌کند. در مثال زیر، اعلان سطر دوم از نوع int است و مقدار string می‌گیرد. پیام خطا در سطر دوم ثبت می‌شود و start چاپ نمی‌شود.

![ورودی نامعتبر، خطای واقعی نوع و کد خروج 1](docs/figures/demo/07-type-error.png)

<a id="vm"></a>

## ماشین مجازی و بایت‌کد

![نمودار شمارندهٔ برنامه و پشتهٔ ماشین مجازی](docs/figures/07_vm_stack.svg)

در [10_vm_trace.nit](examples/10_vm_trace.nit)، PUSH_CONST مقدار ۲ را روی پشته می‌گذارد و DEFINE آن را به x متصل می‌کند. LOAD و PUSH_CONST دو عملوند ۲ و ۳ را روی پشته می‌گذارند. ADD آن‌ها را برمی‌دارد و ۵ را می‌گذارد، PRINT آن را چاپ می‌کند و HALT اجرای برنامه را پایان می‌دهد. جهش‌ها با آدرس دستور کنترل می‌شوند و DEFINE، STORE و دستورهای ورود و خروج دامنه، رفتار shadowing را حفظ می‌کنند. شرح ۲۰ opcode و جدول اثر هر دستور بر پشته در [مستند بایت‌کد](docs/bytecode.md) آمده است.

![ورودی، listing واقعی بایت‌کد و خروجی اجرای VM](docs/figures/demo/06-bytecode.png)

<a id="semantics"></a>

## معناشناسی و منطق هور

[معناشناسی رسمی](docs/formal-semantics.md) چهار قاعدهٔ عملیاتی برای محاسبه، جست‌وجوی نام، شرط و فراخوانی تابع تعریف می‌کند. ρ نام‌ها را به موقعیت حافظه وصل می‌کند و σ مقدار فعلی هر موقعیت را نگه می‌دارد. بخش دلالتی، معنای عبارت‌های خالص را با مقداردهی به متغیرها تعریف می‌کند. [نمونهٔ اجرایی مربوط](examples/17_semantics.nit) رفتار این قواعد را روی چند ورودی نشان می‌دهد.

[منطق هور](docs/hoare-logic.md) برای انتساب، پیش‌شرط x = 7 و پس‌شرط x = 12 را با برنامهٔ x = x + 5 بررسی می‌کند. برای حلقهٔ جمع ۱ تا n، پیش‌شرط n ≥ 0 است. ناوردای 0 ≤ i ≤ n و 2 × sum = i × (i + 1) در هر تکرار حفظ می‌شود. عبارت n − i با هر دور یک واحد کم می‌شود و خروج از حلقه i = n را نتیجه می‌دهد.

![خروجی واقعی نمونه‌های انتساب و حلقه در VM](docs/figures/demo/10-hoare.png)

<a id="tests"></a>

## آزمون‌ها و پوشش مثال‌ها

با Python روی Windows، **۲۹۱ آزمون** بدون خطا یا شکست گذشت. هر **۱۸ مثال** با Interpreter اجرا شد. **۶ مثال** قابل اجرا روی VM هم آزمایش شدند و خروجی آن‌ها با مفسر یکسان بود. تست‌ها از unittest استفاده می‌کنند و شامل رفتار مثبت، خطاهای syntax/type/runtime، بررسی دو افزونه، جداسازی حالت‌های CLI و هم‌ارزی دو backend هستند. [مجموعهٔ تست‌ها](tests/) · [گزارش متنی آزمون‌ها](docs/figures/test-results.txt)

![خلاصهٔ نتیجهٔ اجرای واقعی unittest](docs/figures/demo/08-tests.png)

| فایل ورودی | کاربرد و نتیجهٔ شاخص | مسیر اجرا |
| --- | --- | --- |
| [01_basics](examples/01_basics.nit) | تقدم عملگرها، 70 | Interpreter / VM |
| [02_functions](examples/02_functions.nit) | تابع، فراخوانی و factorial، 120 | Interpreter |
| [03_functional](examples/03_functional.nit) | تابع درجه‌اول، closure و map، فهرست [2, 4, 6, 8] | Interpreter |
| [04_references](examples/04_references.nit) | alias و سلول نگه‌داری‌شده، 99 | Interpreter |
| [05_desugaring](examples/05_desugaring.nit) | حلقهٔ بازه‌ای، حلقهٔ تو‌در‌تو و and | Interpreter |
| [06_objects](examples/06_objects.nit) | مقداردهی و تغییر مختصات به ۳ و ۴ | Interpreter |
| [07_inheritance](examples/07_inheritance.nit) | dispatch از کلاس واقعی، Woof | Interpreter |
| [08_exceptions](examples/08_exceptions.nit) | گرفتن پیام invalid value | Interpreter |
| [09_vm](examples/09_vm.nit) | شرط، حلقه، shadowing و چاپ vm ready | Interpreter / VM |
| [10_vm_trace](examples/10_vm_trace.nit) | بایت‌کد قابل دنبال‌کردن، خروجی ۵ | Interpreter / VM / listing |
| [11_match](examples/11_match.nit) | تطبیق literal، two | Interpreter |
| [12_integration](examples/12_integration.nit) | closure، map، reference، وراثت، match و catch | Interpreter |
| [13_pdf_examples](examples/13_pdf_examples.nit) | بازاجرای یکپارچهٔ نمونه‌های صورت تمرین | Interpreter |
| [14_vm_integration](examples/14_vm_integration.nit) | ترکیب سازه‌های مجاز VM، 14، local، 14 | Interpreter / VM |
| [15_hoare_assignment](examples/15_hoare_assignment.nit) | نمونهٔ انتساب با پس‌شرط x = 12 | Interpreter / VM |
| [16_hoare_loop](examples/16_hoare_loop.nit) | جمع اعداد ۱ تا ۵، خروجی ۱۵ | Interpreter / VM |
| [17_semantics](examples/17_semantics.nit) | محاسبه، lookup، شرط، فراخوانی و تقسیم صحیح | Interpreter |
| [18_lazy](examples/18_lazy.nit) | ارزیابی معوق، ذخیرهٔ نتیجه و اجرای تابع فقط یک بار | Interpreter |

<a id="repository"></a>

## ساختار مخزن و محدودیت‌ها

~~~text
nitlang/        پیاده‌سازی زبان، مفسر، کامپایلر و VM
tests/          تست‌های واحد، منفی، یکپارچگی و VM
examples/       برنامه‌های قابل اجرا با پسوند .nit
docs/           صورت تمرین، گزارش، اسلایدها و مستندات فنی
docs/figures/   نمودارهای معماری، لاگ‌ها و تصاویر ثبت اجرا
docs/scripts/   ابزارهای اختیاری تولید، اجرا و بررسی مستندات
font/           راهنمای فونت و محل نگهداری نسخه‌های مجاز محلی
~~~

- زیرمجموعهٔ VM مقادیر پایه، محاسبات، مقایسه، متغیر و کنترل جریان را پوشش می‌دهد. تابع، لیست، مرجع، کلاس، استثنا، match و lazy در Interpreter اجرا می‌شوند. انتخاب VM برای آن‌ها پیام Unsupported Feature می‌دهد.
- کلاس‌ها در سطح بالای برنامه تعریف می‌شوند، والد پیش از فرزند تعریف می‌شود و super پشتیبانی نمی‌شود. مرجع‌گیری روی متغیر انجام می‌شود و نوع مقصد ثابت است.
- لیست‌ها از ساخت، چاپ و map پشتیبانی می‌کنند. اندیس‌گذاری و تغییر مستقیم عضو پیاده‌سازی نشده‌اند. برای یک عدد منفی می‌توان از عبارت 0 - 1 استفاده کرد.
- دو افزونهٔ موردنیاز گروه دونفره Pattern Matching و Lazy Evaluation صریح هستند. تقسیم سهم اعضا در CONTRIBUTIONS.md ثبت شده است.
- [راهنمای تمرین دفاع](docs/presentation-guide.md) مسیر دمو و پرسش‌های مفهومی را دارد. صفحهٔ ۱۶ صورت تمرین مقررات جلسه، از جمله استفاده از AI در ارائه، را توضیح می‌دهد.
- [منبع گزارش](docs/report-source.html)، [روش بازسازی](docs/report-build.md) و [جدول پوشش الزامات](docs/requirements-checklist.md) برای بررسی و پیگیری جزئیات در دسترس‌اند. فایل خام فونت‌های تجاری جزو بستهٔ ارسال نیست.
