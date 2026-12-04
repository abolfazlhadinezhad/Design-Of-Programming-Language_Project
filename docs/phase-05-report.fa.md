# گزارش فاز پنجم NITLang: Compiler و Stack-Based VM

تاریخ: ۲۰۲۶-۱۲-۰۴ — محیط اجرا: Windows، Python 3.13.13.

## بررسی اولیه و محدوده

قبل از تغییر، `AGENTS.md`، صفحات ۱۱ و ۱۲ `docs/PROJECT.pdf`، مسیر
اجرای قبلی، کدها، مستندات و وضعیت Git بررسی شدند. هر ۱۸۸ تست موجود
موفق بود. طبق PDF، VM باید subset اجباری را در کنار Interpreter
اجرا کند و پوشش قابلیت‌های پیشرفتهٔ Interpreter توسط VM الزامی نیست.

دامنهٔ این اجرا مطابق درخواست صریح فاز پنجم است؛ قسمت VM در نقشهٔ
راه عمومی زیر مرحلهٔ دیگری آمده، ولی این درخواست اجرای آن را اکنون
مجاز کرده است. وارد کارهای فاز ششم، formal semantics یا extension
نشده‌ایم. Interpreter حذف، جایگزین یا برای اجرای opcodeها استفاده
نشده است. فایل `nitlang/interpreter.py` در این فاز تغییر نکرده است.

تغییر قبلی `AGENTS.md` و فایل‌ها/پوشه‌های ثبت‌نشدهٔ `docs/PROJECT.pdf`
و `font/` دست‌کاری یا وارد کامیت‌های این فاز نشده‌اند.

## مسیر اجرا و معماری

هر سه حالت CLI این مسیر مشترک را طی می‌کنند:

```text
Source → Lexer → Parser → Surface AST → Desugaring → Core AST → Type Checker
```

پس از آن:

```text
default:    checked Core AST → Tree-Walk Interpreter → output
--vm:       checked Core AST → Compiler → instruction list → VM → output
--bytecode: checked Core AST → Compiler → instruction listing
```

Compiler در `nitlang/compiler.py` یک تبدیل واقعی AST به دستور است.
VM در `nitlang/vm.py` نه AST را import می‌کند و نه Interpreter را.
بنابراین اجرای دستورها، تفسیر پنهانی AST نیست. تست‌های mock نیز
اجرا با `--vm` را در حالی بررسی می‌کنند که فراخوانی Interpreter.run
عمداً خطا می‌دهد؛ اجرای VM همچنان موفق است. تست جداگانه ثابت می‌کند
حالت listing حتی VirtualMachine.run را هم فراخوانی نمی‌کند.

## subset پشتیبانی‌شده

| قابلیت | وضعیت VM |
| --- | --- |
| Literalهای int، bool و string | پشتیبانی‌شده |
| `+ - * /` و تقدم عملگرها | پشتیبانی‌شده؛ تقسیم صحیح به‌سمت صفر |
| `== != < > <= >=` | مطابق قواعد نوع Interpreter |
| متغیر، تعریف و assignment | پشتیبانی‌شده |
| Print | پشتیبانی‌شده؛ bool با true/false چاپ می‌شود |
| Block، scope و shadowing | پشتیبانی‌شده |
| If/else و conditional jump | پشتیبانی‌شده |
| While و loop | پشتیبانی‌شده |
| For | از راه همان Desugaring قبلی به while و متغیر |
| And | از راه conditional Core و jump با short-circuit |
| Function، recursion، lambda و closure | Unsupported Feature |
| List و map | Unsupported Feature |
| Reference و mutation از طریق آن | Unsupported Feature |
| Class، object و OOP | Unsupported Feature |
| Try/catch/throw و extensionها | خارج از subset؛ ساختارهای exception رد می‌شوند |

پشتیبانی‌نشدن حتی در شاخهٔ اجرا‌نشده نیز بررسی می‌شود. Compiler کل
برنامه را پیش از شروع VM می‌بیند؛ بنابراین هیچ print از source قبل
از خطای Unsupported Feature اجرا نمی‌شود. Syntax Error و Type Error
ابتدا توسط front-end مشترک بررسی می‌شوند؛ کد نامعتبر الزاماً به
مرحلهٔ بررسی subset نمی‌رسد.

## Instruction Set

۲۰ opcode وجود دارد و فقط دستورهای موردنیاز استفاده شده‌اند:

```text
PUSH_CONST LOAD DEFINE STORE
ADD SUB MUL DIV EQ NE LT GT LE GE
JUMP JUMP_IF_FALSE PRINT ENTER_SCOPE EXIT_SCOPE HALT
```

مرجع کاملِ **نام، کاربرد، operand، اثر روی stack و مثال تک‌تک opcodeها**
در [docs/bytecode.md](bytecode.md) قرار دارد.

`DEFINE` با `STORE` متفاوت است: اولی یک نام در scope فعلی می‌سازد؛
دومی نزدیک‌ترین اتصال موجود را تغییر می‌دهد. ENTER_SCOPE و EXIT_SCOPE
مرز بلوک‌ها را حفظ می‌کنند. POP اضافه نشده، زیرا در subset موجود
نتیجهٔ عبارت‌ها توسط تعریف، assignment، print یا jump شرطی مصرف می‌شود.

Bytecode فهرست رکوردهای immutable از نوع `Instruction` است که opcode،
operand اختیاری و محل source اختیاری دارند. آدرس jump، شمارهٔ مطلق و
صفرمبنای instruction است، نه offset بایتی. قالب فایل باینری جدیدی
برای ذخیره روی دیسک ساخته نشده است.

## Compiler چگونه کار می‌کند؟

Literal به PUSH_CONST و خواندن متغیر به LOAD تبدیل می‌شود. برای هر
عملگر دودویی ابتدا سمت چپ، سپس سمت راست و سپس opcode عملگر تولید
می‌شود. در نتیجه ترتیب محاسبه و تقدمِ شکل‌گرفته در AST حفظ می‌شود.

If/else از jump شرطی و jump عبور از شاخهٔ else استفاده می‌کند. برای
while، آدرس ابتدای condition ثبت می‌شود، jump خروج موقت تولید می‌شود،
بدنه و back jump ساخته می‌شوند و مقصد خروج با آدرس واقعی patch می‌شود.
برای conditional expression نیز دو jump تولید می‌شود و فقط یک شاخه
مقدار روی stack باقی می‌گذارد. پس از کل برنامه HALT تولید می‌شود.

For و And دوباره در compiler یا VM پیاده‌سازی نشده‌اند: Desugarer
موجود پیش‌تر آن‌ها را به Core تبدیل می‌کند. نام‌های داخلی حلقه و scope
تازهٔ هر تکرار همان قراردادهای فاز سوم را حفظ می‌کنند. ورودی Compiler
باید Core AST بررسی‌شده باشد.

## VM چگونه کار می‌کند؟

ماشین دارای instruction list، `pc`، operand `stack` و `scopes` است.
حلقهٔ fetch/decode/execute دستور جاری را می‌خواند، PC را جلو می‌برد
و اثر opcode را اعمال می‌کند؛ jump می‌تواند PC را با مقصد مشخص عوض
کند. top پشته، سمت راست است و برای عملگر دودویی ابتدا right و سپس
left از stack برداشته می‌شوند.

هر scope یک dictionary از نام به مقدار primitive است؛ references
در این backend نیستند، بنابراین Cell اضافه‌ای برای متغیرهای VM لازم
نیست. هر دور while بلوک محلی تازه دارد. LOAD و STORE از scope فعلی
به بیرون جست‌وجو می‌کنند. DEFINE هم‌نام در یک scope خطا می‌دهد، ولی
تعریف هم‌نام در scope داخلی مجاز است.

تقسیم از float استفاده نمی‌کند؛ علامت نتیجه جداگانه و اندازه با تقسیم
صحیح محاسبه می‌شود تا هم اعداد بزرگ و هم truncation به‌سمت صفر با
Interpreter یکسان بمانند. Bool و int از نظر نوع جدا هستند.

## مثال کامل واقعی: Source تا Output

فایل `examples/10_vm_trace.nit`:

```nit
let x = 2
print(x + 3)
```

Core AST واقعیِ تولیدشده توسط front-end، همراه line/column، در
[مرجع Bytecode](bytecode.md#complete-real-example) ثبت شده است.
خروجی واقعی دستور زیر:

```powershell
python -m nitlang examples/10_vm_trace.nit --bytecode
```

```text
0000 PUSH_CONST 2
0001 DEFINE 'x'
0002 LOAD 'x'
0003 PUSH_CONST 3
0004 ADD
0005 PRINT
0006 HALT
```

trace زیر از callback واقعی VM گرفته شده است؛ PC و Stack مربوط به
**پیش از اجرای همان instruction** هستند:

| PC | Instruction | Operand Stack |
| --- | --- | --- |
| 0 | PUSH_CONST 2 | `[]` |
| 1 | DEFINE 'x' | `[2]` |
| 2 | LOAD 'x' | `[]` |
| 3 | PUSH_CONST 3 | `[2]` |
| 4 | ADD | `[2, 3]` |
| 5 | PRINT | `[5]` |
| 6 | HALT | `[]` |

خروجی واقعی VM و Interpreter هر دو `5` است. در پایان stack خالی و
variable storage برابر `[{'x': 2}]` است. این trace توسط تست اجرا و
بررسی می‌شود؛ VM جدول ازپیش‌آماده را به‌جای اجرا برنمی‌گرداند.

## نمونهٔ بزرگ‌تر و خروجی واقعی دو backend

فایل `examples/09_vm.nit` شامل for، while، شرط، and، shadowing با نوع
متفاوت و short-circuit روی تقسیم بر صفر است. این دو دستور خروجی
کاملاً یکسان داشتند:

```powershell
python -m nitlang examples/09_vm.nit
python -m nitlang examples/09_vm.nit --vm
```

```text
10
3
2
1
vm ready
inner
10
false
```

هر دو با کد خروج صفر و stderr خالی اجرا شدند.

نمونهٔ قبلی `05_desugaring.nit` فقط حلقه ندارد و در خط ۹ از ref نیز
استفاده می‌کند. اجرای آن با Interpreter همچنان صحیح است؛ اجرای آن
با `--vm` عمداً کد خروج ۱، stdout خالی و این پیام واقعی را دارد:

```text
Unsupported Feature at 9:14: VM backend does not support references
```

## کنترل خطا و Bytecode نامعتبر

قبل از اجرا، شکل رکوردها، opcode معتبر، نوع operand، مقصد jump و
وجود HALT پایانی بررسی می‌شوند. هنگام اجرا، کمبود operand، نوع نادرست
عملگر یا شرط، نام تعریف‌نشده، تعریف تکراری، STORE با نوع جدید، خروج
از scope سراسری و حالت نامعتبر stack/scope در HALT خطای کنترل‌شده
می‌دهند. تقسیم بر صفر همان پیام و محل source مربوط به Interpreter
را حفظ می‌کند. هیچ traceback پایتون برای این خطاهای معمول لازم نیست.

این کنترل‌ها full static verifier برای تمام مسیرهای bytecode یا اثبات
پایان‌پذیری نیستند. حلقهٔ معتبرِ بی‌نهایت همان‌طور بی‌نهایت است؛ برای
اجرای برنامه instruction limit اضافه نشده است.

## دستورهای بررسی و نتایج واقعی

```powershell
python --version
python -m unittest discover -v
python -m unittest -v
python -m nitlang examples/01_basics.nit --vm
python -m nitlang examples/09_vm.nit --vm
python -m nitlang examples/10_vm_trace.nit --vm
python -m nitlang examples/10_vm_trace.nit --bytecode
git diff --check
```

نسخهٔ اجرا `Python 3.13.13` بود. هر دو دستور unittest با **۲۳۱ تست
موفق** و کد خروج صفر پایان یافتند: ۴۳ test method جدید علاوه بر هر
۱۸۸ تست قبلی. subTestهای جدولی جداگانه در این عدد شمرده نشده‌اند.
تست‌ها خروجی واقعی دو backend را برای عملگرها، مقادیر مختلف، scope،
حلقه‌های تو‌در‌تو، بازه‌های خالی/منفی، شرط‌ها و short-circuit مقایسه
می‌کنند. مسیرهای خطا و bytecode نامعتبر نیز تست دارند.

هر ۱۰ فایل نمونه با Interpreter دوباره اجرا شد؛ همه کد خروج صفر و
stderr خالی داشتند:

| نمونه | خطوط خروجی به‌ترتیب |
| --- | --- |
| `01_basics.nit` | `70` |
| `02_functions.nit` | `30`، `functions are ready`، `120`، `1` |
| `03_functional.nit` | `10`، `8`، `5`، `13`، `[2, 4, 6, 8]`، `[]` |
| `04_references.nit` | `20`، `30`، `40`، `30`، `99` |
| `05_desugaring.nit` | `0`، `1`، `2`، `3`، `4`، `false`، `true`، `9` |
| `06_objects.nit` | `3`، `4` |
| `07_inheritance.nit` | `Woof` |
| `08_exceptions.nit` | `invalid value` |
| `09_vm.nit` | `10`، `3`، `2`، `1`، `vm ready`، `inner`، `10`، `false` |
| `10_vm_trace.nit` | `5` |

نمونه‌های ۰۱، ۰۹ و ۱۰ که داخل subset هستند، با VM نیز اجرا و با
خروجی Interpreter مقایسه شدند؛ خروجی‌ها یکسان بودند. بررسی whitespace
موفق است؛ هشدار LF/CRLF تنظیم مخزن به‌معنای شکست این بررسی نیست.

## فایل‌ها و کامیت‌ها

- `nitlang/bytecode.py`: opcodeها، Instruction و disassemble.
- `nitlang/compiler.py`: تبدیل Core بررسی‌شده، حل آدرس jump و رد feature.
- `nitlang/vm.py`: storage، PC، stack و حلقهٔ اجرای مستقل.
- `nitlang/__main__.py`: انتخاب backend و listing با front-end مشترک.
- `nitlang/errors.py`: خطای صریح Unsupported Feature.
- تست‌ها: `test_bytecode.py`، `test_compiler.py`، `test_vm.py`، `test_vm_cli.py`.
- نمونه‌ها: `09_vm.nit` و `10_vm_trace.nit`؛ نمونه‌های قبلی تغییر نکردند.
- مستندات: README، language-spec، bytecode.md و همین گزارش.

کامیت‌ها، هر کدام بعد از تست:

| شناسه | پیام |
| --- | --- |
| `cca8ced` | `feat: define the bytecode instruction set` |
| `c158c58` | `feat: compile core expressions variables and scopes` |
| `05ec9d7` | `feat: compile core control flow and resolve jump targets` |
| `cda68c3` | `feat: implement the stack-based virtual machine` |
| `3921bc1` | `feat: add VM and bytecode CLI modes with backend comparisons` |

مستندات با پیام `docs: document VM instructions traces and phase five results`
در کامیت مستقل ثبت می‌شوند؛ شناسهٔ آن با `git log -1 --oneline`
قابل مشاهده است. push، تغییر remote، تغییر شاخه یا بازنویسی تاریخچه
انجام نشده است.

## محدودیت‌ها

VM عمداً فقط subset اجباری را دارد. function، closure، list، reference،
OOP و exception باید با backend پیش‌فرض اجرا شوند. serialization،
optimizer، debugger CLI، instruction limit و قابلیت‌های بعدی اضافه
نشده‌اند. runtime و تست‌ها همچنان فقط از کتابخانهٔ استاندارد Python
استفاده می‌کنند. formal semantics و کارهای Phase 06 انجام نشده‌اند.
