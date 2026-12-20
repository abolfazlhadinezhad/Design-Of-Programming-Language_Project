# راهنمای تمرین پیش از ارائهٔ NITLang

این متن برای مطالعه و تمرین **قبل از جلسه** است. طبق PROJECT.pdf
استفاده از AI در جلسهٔ ارائه مجاز نیست. هدف، فهم کد و پیش‌بینی رفتار
برنامه است، نه حفظ جواب‌ها. نام دانشجو و گروه هنوز ثبت قطعی نشده‌اند.

[اسلایدهای ارائه](presentation.pdf) به همان ترتیب، از معماری و رفتار زبان تا
اجرای بایت‌کد، استدلال‌های درستی و دموی ترکیبی پیش می‌روند. برای توضیح
دمو می‌توانید ابتدا خروجی را پیش‌بینی کنید و بعد اجرای برنامه را نشان دهید.

## نقشهٔ فایل‌های اصلی

| فایل | نقش قابل توضیح در دفاع |
| --- | --- |
| `nitlang/__main__.py` | خواندن UTF-8، front-end مشترک و انتخاب Interpreter، VM یا listing |
| `lexer.py` | کاراکترها را به Token دارای line/column تبدیل می‌کند |
| `parser.py` | recursive descent، تقدم عملگرها و ساخت AST |
| `nodes.py` | dataclassهای صریحِ expression و statement؛ For/And سطحی و Match واقعی |
| `desugar.py` | For را به Block/Let/While و And را به ConditionalExpression تبدیل می‌کند |
| `checker.py` | بررسی ایستا؛ FunctionType، ListType، ReferenceType و ClassType |
| `environment.py` | lookup نزدیک‌ترین نام، assignment و capture نگاشت نام به Cell |
| `memory.py` | Cell به‌عنوان location و Reference به‌عنوان value دارای target |
| `interpreter.py` | اجرای Core؛ FunctionValue، objectها و سیگنال‌های مجزای return/throw |
| `bytecode.py` | ۲۰ opcode، رکورد Instruction و disassemble |
| `compiler.py` | Core بررسی‌شده را به instruction تبدیل می‌کند؛ jumpها patch می‌شوند |
| `vm.py` | fetch/decode/execute با PC، stack و scope dictionary؛ بدون اجرای AST |
| `errors.py` | Syntax/Type/Runtime Error و Unsupported Feature |
| `tests/` | تست‌های مستقل، منفی، مرزی و ترکیبی؛ backend comparison |
| `docs/scripts/` | ابزار مستندسازی/گزارش؛ وابستگی اجرای زبان نیستند |

## مسیر یک برنامه

فایل `examples/09_vm.nit` را باز کنید. ابتدا lexer و parser درخت
سطحی می‌سازند. Desugarer حلقهٔ for و and را پایین می‌آورد. checker
کل Core را بررسی می‌کند و هنوز print اجرا نشده است. بدون flag،
Interpreter درخت را می‌پیماید؛ با --vm همان درخت compile و سپس
instructionها اجرا می‌شوند. با --bytecode فقط listing چاپ می‌شود.

## مفاهیمی که باید بتوانید روی کد نشان دهید

**Scope:** find از محیط فعلی شروع می‌کند و به والد lexical می‌رود.
تعریف محلی Cell تازه دارد؛ assignment نزدیک‌ترین Cell را عوض می‌کند.
در capture نام‌ها کپی ولی Cellها مشترک هستند، پس shadowing بعدی
binding تابع قبلی را عوض نمی‌کند و mutation قدیمی دیده می‌شود.

**Variable در برابر Reference:** a نام است؛ Cell مربوط به a یک
location است؛ عدد داخل آن value است. در `let b = ref a`، Cell مربوط
به b یک Reference value نگه می‌دارد که به Cell a اشاره می‌کند.
`b := 20` مقصد را تغییر می‌دهد ولی `b = ref other` خود reference را.

**Closure:** makeAdder(5) یک lambda برمی‌گرداند که محیط captured با
Cell پارامتر x را نگه می‌دارد. call بعدی lambda برای y Cell تازه دارد
و والدش captured environment است، نه محیط caller.

**Type Checker:** آن را با مثال `print("start")` و assignment نامعتبر
امتحان کنید: نباید start چاپ شود. حتی شاخهٔ انتخاب‌نشدهٔ match/and و
handler اجرا‌نشده بررسی می‌شود. Type checking، اجرای آزمایشی نیست.

**Desugaring:** تفاوت For و While را در AST نشان دهید. boundها یک بار
cache و index داخلی با نام غیرقابل‌نوشتنِ `$...` ساخته می‌شود. i هر
تکرار Cell تازه دارد. تغییر i پیشروی counter داخلی را عوض نمی‌کند.

**OOP:** هر new جدول Cellهای فیلد مستقل می‌سازد. متد bound، this را
نگه می‌دارد. جدول کلاس واقعی فرزند شامل inherited entryها و override
است؛ متغیر parent-typed باعث انتخاب بدنهٔ والد نمی‌شود.

**Exception:** `_ReturnSignal` و `_ThrownSignal` جدا هستند. catch
فقط throw صریح با payload string را می‌گیرد. اثر mutation قبل از
throw rollback نمی‌شود. خطای تقسیم بر صفر با throw اشتباه گرفته نمی‌شود.

**VM:** AST در VM وجود ندارد. ترتیب operandها روی stack، مقصد مطلق
jump، فرق DEFINE و STORE و علت ENTER_SCOPE/EXIT_SCOPE را توضیح دهید.
opcode POP اضافه نشده، چون statementهای subset مقدار باقی نمی‌گذارند.

**Extension:** Match subject را یک بار و فقط arm منتخب را اجرا می‌کند؛
اولین literal یکسان از نظر نوع و مقدار برنده است. wildcard نهایی
الزامی و همهٔ armها statically checked هستند. bool با int یکی نیست.
افزونهٔ دوم Lazy Evaluation است: `lazy(e)` یک thunk با محیط lexical می‌سازد و `force` اولین نتیجهٔ موفق را ذخیره می‌کند. برای دمو `python -m nitlang examples/18_lazy.nit` را اجرا کنید. دو عضو طبق [CONTRIBUTIONS.md](../CONTRIBUTIONS.md) بخش‌های اصلی را ارائه می‌کنند.

## پرسش‌های تمرینی و پاسخ کوتاه

1. **اگر caller متغیر x هم‌نام داشته باشد؟** تابع از محیط تعریف lookup
   می‌کند؛ مثال lexical scope را با مقدار caller متفاوت اجرا کنید.
2. **چرا دو closure مقدار یکسانی ندارند؟** هر اجرای سازنده محیط call
   و Cellهای پارامتر مستقل دارد؛ دو closure یک call ممکن است Cell مشترک داشته باشند.
3. **آیا Call-by-Value یعنی object کپی عمیق می‌شود؟** خیر؛ valueِ
   handle یا Reference کپی می‌شود. تغییر پارامتر با تغییر object مقصد فرق دارد.
4. **چرا `false and 1` خطاست ولی `false and (1/0==0)` نه؟** اولی
   ناسازگاری static دارد؛ دومی از نظر نوع bool است و runtime آن arm را اجرا نمی‌کند.
5. **اگر wildcard match نباشد؟** Type Error؛ حتی اگر تمام boolها نوشته شوند.
6. **آیا فرزند، init والد را خودکار اجرا می‌کند؟** فقط اگر init خودش
   را تعریف نکند آن را به ارث می‌برد؛ init جدید جایگزین است. field مقداردهی‌نشده خطا می‌دهد.
7. **چرا `ref[Dog]` را به `ref[Animal]` تبدیل نمی‌کنیم؟** نوشتن یک
   Animal معمولی از آن alias، نوع Cell اصلی Dog را نقض می‌کرد.
8. **اگر VM function ببیند چه می‌شود؟** Unsupported Feature قبل از
   اجرای هر source statement؛ fallback پنهانی وجود ندارد.
9. **فرق تست و Hoare proof چیست؟** تست تعدادی اجرا را مشاهده می‌کند؛
   invariant و variant دربارهٔ همهٔ ورودی‌های دارای precondition استدلال می‌کنند.
10. **چه محدودیتی هنوز هست؟** محدودهٔ VM، top-level class، annotation
    recursion، نبود list indexing، no super و invariant بودن امضای function/reference.

## ترتیب دموی پیشنهادی

ابتدا قبل از اجرا خروجی را پیش‌بینی کنید، سپس دستور را بزنید و علت را
روی AST/Environment یا stack نشان دهید:

```powershell
python -m nitlang examples/13_pdf_examples.nit
python -m nitlang examples/03_functional.nit
python -m nitlang examples/04_references.nit
python -m nitlang examples/12_integration.nit
python -m nitlang examples/11_match.nit
python -m nitlang examples/09_vm.nit --vm
python -m nitlang examples/10_vm_trace.nit --bytecode
python -m nitlang examples/16_hoare_loop.nit --vm
python -m unittest discover -v
```

سپس یک نام و مقدار را در کپی موقت برنامه عوض کنید و رفتار را پیش‌بینی
کنید. نمونهٔ منفی و قسمتی از tests را هم توضیح دهید. لازم نیست کل
گزارش را حفظ کنید؛ باید بتوانید مسیر داده و کنترل را در فایل واقعی پیدا کنید.
