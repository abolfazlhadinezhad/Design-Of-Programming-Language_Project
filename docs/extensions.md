# افزونه‌های پیشرفتهٔ NITLang

گروه دونفره برای پوشش الزام صفحهٔ ۱۳ صورت پروژه دو قابلیت مستقل را انتخاب کرده است. Pattern Matching و Lazy Evaluation هر دو در نحو، AST، بررسی ایستای نوع و زمان اجرا حضور دارند. مجموعهٔ تست‌ها رفتار مثبت و خطاهای هر دو را بررسی می‌کند.

## ۱. Pattern Matching

### نحو و نمونه

```nit
let x = 2
let result = match x {
    1 -> "one"
    2 -> "two"
    _ -> "other"
}
print(result)
```

```powershell
python -m nitlang examples/11_match.nit
```

خروجی `two` است. عبارت `match` یک مقدار تولید می‌کند و می‌تواند در initializer، انتساب، آرگومان، return یا عبارت بزرگ‌تر به کار رود. الگوهای literal از نوع int، bool یا string و یک wildcard با علامت `_` پشتیبانی می‌شوند. wildcard باید دقیقاً یک بار و در پایان بیاید تا برای هر مقدار یک شاخه وجود داشته باشد. ترتیب شاخه‌ها تعیین‌کننده است؛ در تکرار الگو، اولین مورد انتخاب می‌شود.

### مسیر پیاده‌سازی

| لایه | محل و وظیفه |
| --- | --- |
| Lexer | [`lexer.py`](../nitlang/lexer.py)، کلیدواژهٔ `match` و توکن‌های literal، `_` و `->` |
| Parser | [`parser.py`](../nitlang/parser.py)، متد `_match_expression` برای subject و armها |
| AST | [`nodes.py`](../nitlang/nodes.py)، گره‌های `Match` و `MatchArm`، در wildcard مقدار `pattern=None` |
| Desugaring | [`desugar.py`](../nitlang/desugar.py)، تبدیل بازگشتی subject و body هر arm |
| Type Checker | [`checker.py`](../nitlang/checker.py)، `_expression_type`، بررسی نوع subject و pattern، wildcard نهایی و نوع مشترک نتیجه از `_join` |
| Interpreter | [`interpreter.py`](../nitlang/interpreter.py)، `_evaluate`، ارزیابی subject دقیقاً یک بار و ارزیابی فقط body اولین شاخهٔ منطبق |
| Compiler | [`compiler.py`](../nitlang/compiler.py)، گزارش `Unsupported Feature` برای این گره در VM |

برای نمونه، اگر subject تابعی باشد که شمارنده را زیاد می‌کند، شمارنده فقط یک بار افزایش می‌یابد. شاخه‌ای مانند `10 / 0` در صورت انتخاب‌نشدن اجرا نمی‌شود، ولی همهٔ شاخه‌ها قبل از اجرا از نظر نوع بررسی می‌شوند. برابری `true` و `1` معتبر نیست، زیرا نوع literal باید با نوع subject یکسان باشد. الگوهای ساختارشکن، guard و binding متغیر در دامنهٔ این افزونه قرار ندارند.

### آزمون‌ها

```powershell
python -m unittest tests.test_match_parser tests.test_match -v
```

تست‌ها نحو arm، الگوهای منفی، wildcard، نوع‌های ناسازگار، ترتیب شاخه، subject دارای اثر جانبی، ارزیابی شاخهٔ منتخب، ترکیب با list و lambda، و مرز VM را پوشش می‌دهند.

## ۲. Lazy Evaluation (Call-by-Need)

### نحو و نمونه

دو سازهٔ زبانی صریح اضافه شده‌اند. `lazy(expression)` مقدار معوق از نوع `lazy[T]` می‌سازد و اجرای expression را به اولین `force(...)` منتقل می‌کند. `force(lazyValue)` مقدار نوع T را برمی‌گرداند. پس از اولین ارزیابی موفق، نتیجه در همان شیء ذخیره می‌شود؛ forceهای بعدی آن را مستقیماً می‌خوانند.

```nit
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
```

```powershell
python -m nitlang examples/18_lazy.nit
```

![خروجی واقعی lazy و force](figures/demo/18-lazy.png)

خروجی چهار خط `0`، `42`، `42` و `1` است. خط اول نشان می‌دهد هنگام ساخت thunk تابع اجرا نشده است؛ اولین force مقدار را محاسبه و شمارنده را افزایش می‌دهد؛ دومین force نتیجهٔ ذخیره‌شده را می‌خواند. متغیر unused هیچ‌گاه force نمی‌شود، بنابراین تقسیم بر صفر آن رخ نمی‌دهد.

### مسیر پیاده‌سازی

| لایه | محل و وظیفه |
| --- | --- |
| Lexer | [`lexer.py`](../nitlang/lexer.py)، کلیدواژه‌های `lazy` و `force` |
| Parser | [`parser.py`](../nitlang/parser.py)، `_primary` برای دو سازهٔ پرانتزی و `_type_annotation` برای `lazy[T]`؛ `force` می‌تواند دستور مستقل باشد |
| AST | [`nodes.py`](../nitlang/nodes.py)، دو گرهٔ `Lazy` و `Force` با expression و مکان متن |
| Desugaring | [`desugar.py`](../nitlang/desugar.py)، بازنویسی operand و حفظ گرهٔ lazy/force |
| Type Checker | [`checker.py`](../nitlang/checker.py)، `LazyType` و `_expression_type`؛ بررسی operand به صورت ایستا، رد void و رد force روی نوع معمولی، نمایش و سازگاری نوع `lazy[T]` |
| محیط | [`environment.py`](../nitlang/environment.py)، `capture()` نگاشت lexical را می‌گیرد و Cellهای زنده را مشترک نگه می‌دارد |
| Interpreter | [`interpreter.py`](../nitlang/interpreter.py)، `LazyValue` و `_evaluate` با expression، محیط تعریف، مقدار ذخیره‌شده، پرچم‌های `ready` و `evaluating` |
| Compiler | [`compiler.py`](../nitlang/compiler.py)، خطای کنترل‌شده برای lazy/force در زیرمجموعهٔ VM |

### چرخهٔ عمر مقدار معوق

```mermaid
flowchart TD
  A["lazy(e): capture environment"] --> B["Pending thunk"]
  B -->|force| C["Evaluate e in definition environment"]
  C -->|Success| D["Store value; ready = true"]
  C -->|Error or throw| B
  D -->|force again| E["Return cached value"]
  E --> D
```

تعویق ارزیابی با بسته‌بندی AST و محیط تعریف انجام می‌شود. thunk هنگام ساخت هیچ اجرای محاسباتی ندارد. اگر قبل از اولین force مقدار یک متغیر captureشده تغییر کند، مقدار جدید دیده می‌شود؛ بعد از force موفق نتیجهٔ کش‌شده ثابت می‌ماند. انتساب یک thunk به متغیر دیگر همان شیء را در اختیار دو نام قرار می‌دهد، بنابراین cache نیز مشترک است.

پرچم `evaluating` مانع force چرخه‌ای همان thunk می‌شود و Runtime Error با مکان متن گزارش می‌کند. اگر محاسبه throw کند، `finally` پرچم در حال اجرا را پاک می‌کند؛ force بعدی می‌تواند دوباره تلاش کند. خطای نوع حتی برای عبارت معوق استفاده‌نشده پیش از اجرا گزارش می‌شود. خطای runtime محاسبه تنها در زمان force رخ می‌دهد. نوع `lazy[T]` می‌تواند به عنوان نوع پارامتر یا نتیجهٔ تابع و داخل نوع‌های ترکیبی استفاده شود. چاپ مستقیم thunk عبارت `<lazy>` می‌دهد و آن را اجرا نمی‌کند.

فراخوانی معمولی توابع همچنان eager و call-by-value است. قابلیت call-by-need برای expressionهایی فعال می‌شود که برنامه‌نویس به‌صراحت در `lazy(...)` قرار می‌دهد. این تصمیم semantics الزامی زبان را حفظ می‌کند. VM فقط زیرمجموعهٔ اجباری را اجرا می‌کند و این افزونه در مفسر درختی قرار دارد.

### آزمون‌ها و بررسی مستقل

```powershell
python -m unittest tests.test_lazy -v
python -m nitlang examples/18_lazy.nit --lexer
python -m nitlang examples/18_lazy.nit --parser
python -m nitlang examples/18_lazy.nit --checker
```

۹ تست ویژه، تعویق عبارت استفاده‌نشده، memoization مشترک، محیط lexical و lazy تو‌در‌تو، mutation قبل از اولین force، تقسیم بر صفر در force، تلاش مجدد بعد از throw، force چرخه‌ای، Type Error و تبدیل نحوی داخل lazy را بررسی می‌کنند. تست آخر مرز VM را نیز بررسی می‌کند.

## جمع‌بندی

Pattern Matching انتخاب شاخه را بر اساس ساختار الگوی literal و مقدار subject انجام می‌دهد. Lazy Evaluation زمان محاسبهٔ expression را کنترل و اولین نتیجهٔ موفق را memoize می‌کند. هر دو سازه در AST حضور دارند و Type Checker و Interpreter آن‌ها را مستقیماً پشتیبانی می‌کنند. مسیر کامل NITLang در [گزارش دانشگاهی](report.pdf) و [مشخصات زبان](language-spec.md) شرح داده شده است.
