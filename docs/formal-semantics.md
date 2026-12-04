# معناشناسی رسمی سادهٔ NITLang

این سند الزام صفحهٔ ۱۲ PROJECT.pdf را برای بخش کوچکی از زبان پوشش
می‌دهد؛ ادعای معناشناسی کاملِ تمام featureها یا اثبات رسمی پیاده‌سازی
ندارد. قواعد با `Environment`، `Cell` و ترتیب اجرای Interpreter
سازگارند و برای برنامه‌ای به کار می‌روند که قبلاً Type Checker را
گذرانده باشد. خطا و throw در اولین نقطهٔ وقوع به بیرون منتقل می‌شوند.

## نمادهای مشترک

- `rho`: محیط lexical؛ lookup نام را به یک موقعیت حافظهٔ `ell` می‌رساند.
- `sigma`: محتوای موقعیت‌ها؛ `sigma(ell)` مقدار فعلی Cell است.
- موقعیت‌ها آدرس RAM نیستند؛ نمایش انتزاعیِ هویت شیء Cell هستند.
- `eval(e, rho, sigma) = (v, sigma')`: ارزیابی عبارت، مقدار و حافظهٔ
  جدید را می‌دهد. وجود حافظهٔ خروجی مهم است، چون call در عبارت می‌تواند mutation کند.
- `exec(B, rho, sigma) = (control, sigma')`: اجرای statement/block؛
  control می‌تواند `Normal`، `Return(v)` یا خطا/throw باشد.
- `child(rho)` یک محیط تازه با والد rho است. بلوک‌ها scope تازه
  می‌سازند؛ تغییر Cellهای بیرونی باقی می‌ماند ولی نام محلی بیرون نمی‌رود.

خروجی print در این قواعد خلاصه مدل نشده است؛ نمونه‌های اجرایی برای
مشاهدهٔ نتیجه print دارند. نمونهٔ مشترک واقعی: `examples/17_semantics.nit`.

## ۱. Literal و عبارت حسابی — Operational Semantics

```text
eval(n, rho, sigma) = (n, sigma)

eval(e1, rho, sigma0) = (a, sigma1)
eval(e2, rho, sigma1) = (b, sigma2)
apply(op, a, b) = c
------------------------------------------------
eval(e1 op e2, rho, sigma0) = (c, sigma2)
```

اول سمت چپ و سپس سمت راست ارزیابی می‌شود. هر دو مقدار برای عملگرهای
حسابی باید int باشند؛ این شرط پیش از اجرا توسط checker بررسی می‌شود.
ساختار AST تقدم عملگرها را تعیین کرده است. اگر یک operand خطا بدهد،
ادامهٔ محاسبه انجام نمی‌شود. جمع، تفریق و ضرب معنای صحیح معمول دارند.

تقسیم از float استفاده نمی‌کند:

```text
q = abs(a) // abs(b)                       (b != 0)
truncdiv(a,b) = -q  if (a < 0) != (b < 0)
truncdiv(a,b) =  q  otherwise
apply(/, a, 0) = RuntimeError("division by zero")
```

مثال: با `x = 4`، عبارت `(x + 2) * 3` ابتدا ۶ و سپس ۱۸ می‌شود.
`(0 - 7) / 2` برابر منفی ۳ است، نه منفی ۴. این همان رفتار
`Interpreter._evaluate` و عملیات DIV در VM است.

## ۲. Variable lookup — Operational Semantics

```text
lookup(rho, x) = ell
sigma(ell) = v
-----------------------------------------
eval(x, rho, sigma) = (v, sigma)
```

lookup از نزدیک‌ترین محیط شروع می‌کند و از والد lexical بالا می‌رود؛
محیط فراخواننده جای محیط lexical تعریف تابع را نمی‌گیرد. نبود نام
ابتدا Type Error و، اگر checker دور زده شود، Runtime Error است.

مثال اجرایی:

```nit
let x = 4
{
    let x = 9
    print(x)
}
print(x)
```

نام داخلی به Cell دیگری می‌رسد؛ خروجی ۹ و سپس ۴ است.
`Environment.capture()` نگاشت نام‌های قابل‌مشاهده را کپی می‌کند ولی
Cellها مشترک‌اند؛ بنابراین shadowing بعدی اتصال closure را عوض
نمی‌کند و mutation همان Cell برای closure قابل مشاهده است.

## ۳. Conditional — Operational Semantics

```text
eval(b, rho, sigma0) = (true, sigma1)
exec(Bthen, child(rho), sigma1) = (k, sigma2)
----------------------------------------------------
exec(if b then Bthen else Belse, rho, sigma0) = (k, sigma2)

eval(b, rho, sigma0) = (false, sigma1)
exec(Belse, child(rho), sigma1) = (k, sigma2)
----------------------------------------------------
exec(if b then Bthen else Belse, rho, sigma0) = (k, sigma2)
```

شرط یک بار ارزیابی می‌شود و فقط یک شاخه اجرا می‌شود. در صورت نبود
else و false بودن شرط، نتیجه `Normal` با همان حافظهٔ پس از شرط است.
`Return` یا `Throw` شاخه بدون تبدیل‌شدن به نتیجهٔ عادی منتقل می‌شود.
مثال `if x > 0 then { print("positive") } else { print("nonpositive") }`
با x برابر ۴ فقط `positive` را چاپ می‌کند. checker هر دو شاخه را
پیش از اجرا بررسی می‌کند؛ انتخاب runtime جای بررسی static را نمی‌گیرد.

## ۴. Function call — Operational Semantics

```text
eval(callee, rhoCaller, sigma0) = (<p1..pn, body, rhoDef>, sigmaC)
eval(a1, rhoCaller, sigmaC) = (v1, sigma1)
...
eval(an, rhoCaller, sigma(n-1)) = (vn, sigmaN)
ell1..elln are fresh parameter locations
sigmaP = sigmaN[ell1 <- v1, ..., elln <- vn]
rhoLocal = child(rhoDef)[p1 -> ell1, ..., pn -> elln]
exec(body, rhoLocal, sigmaP) = (Return(v), sigmaR)
--------------------------------------------------------
eval(callee(a1..an), rhoCaller, sigma0) = (v, sigmaR)
```

callee اول و آرگومان‌ها به‌ترتیب چپ به راست در محیط فراخواننده ارزیابی
می‌شوند: Eager/Call-by-Value. بدنه در فرزندِ محیط تعریف اجرا می‌شود،
نه فرزند محیط فراخواننده. هر call Cellهای پارامتر مستقل دارد. در
پایان عادیِ تابع void، نتیجه `()` است؛ return از هر بلوک داخلی تا
مرز همان call بالا می‌آید. throw یا Runtime Error به handler/CLI
منتقل می‌شود. تعداد و نوع آرگومان‌ها قبلاً بررسی شده‌اند.

```nit
func addFive(n:int):int = {
    return n + 5
}
print(addFive(4))
```

مقدار ۴ در Cell تازهٔ n قرار می‌گیرد و خروجی ۹ است. assignment به
n متغیر caller را عوض نمی‌کند؛ اما اگر مقدار آرگومان Reference باشد،
کپی مقدار Reference همچنان همان Cell مقصد را نگه می‌دارد. این مدل
کپی عمیق object/list نیست. memory در مدل انتزاعی پس از call نگه
داشته می‌شود؛ locationهای دارای reference/closure زنده می‌مانند و
مدیریت واقعی عمر اشیا به Python واگذار شده است.

ثبت تابع پیش از capture، binding خود تابع را برای recursion قابل
دسترسی می‌کند. متد bound نیز FunctionValue است که this در محیط آن
قرار گرفته؛ قواعد بالا جای مدل کامل dispatch/OOP را نمی‌گیرند.

## ۵. نمونهٔ Denotational Semantics برای عبارت‌های خالص

برای این بخش فقط literal، lookup و عملگرهای پایهٔ بدون call، IO یا
mutation را در نظر می‌گیریم. `D[e](rho,sigma)` مقدار ریاضی عبارت یا
خطا را می‌دهد و حافظه را تغییر نمی‌دهد:

```text
D[n](rho,sigma)       = n
D[x](rho,sigma)       = sigma(lookup(rho,x))
D[e1 + e2](rho,sigma) = D[e1](rho,sigma) + D[e2](rho,sigma)
D[e1 * e2](rho,sigma) = D[e1](rho,sigma) * D[e2](rho,sigma)
D[e1 / e2](rho,sigma) = truncdiv(D[e1](rho,sigma), D[e2](rho,sigma))
```

تقسیم بر صفر به Error می‌رسد و خطا به عبارت بزرگ‌تر منتقل می‌شود.
این تعریف روی intهای معتبر است؛ string+int را تعریف نمی‌کند، چون
checker آن را رد کرده است. با lookup(x) برابر موقعیتی با مقدار ۴:

```text
D[(x+2)*3](rho,sigma) = (4+2)*3 = 18
```

تفاوت دو نگاه: Operational مراحل اجرای این نمونه را توضیح می‌دهد؛
Denotational مستقیماً تابعی از محیط/حافظه به معنای عبارت تعریف می‌کند.
این قواعد برای عبارت‌های effectful تعمیم داده نشده‌اند.

## ارتباط با کد و بررسی اجرایی

- lookup و capture: `nitlang/environment.py` و `nitlang/memory.py`.
- عملگر، if و call: `nitlang/interpreter.py`.
- شرایط نوع: `nitlang/checker.py`.
- نمونه: `python -m nitlang examples/17_semantics.nit`.
- تست: `tests.test_final_examples.FinalExampleTests.test_semantics_examples`.

تست، سازگاری مثال با پیاده‌سازی را بررسی می‌کند؛ اثبات مکانیکیِ
درستی کل Interpreter یا VM ادعا نشده است.
