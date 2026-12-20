# NITLang language specification — Final implementation

This document describes the implemented subset of the locally supplied project PDF. The required bytecode subset and two advanced extensions, Pattern Matching and explicit Lazy Evaluation, are implemented. Final [formal semantics](formal-semantics.md), [Hoare logic](hoare-logic.md), and the [Persian academic report](report.pdf) document behavior and limitations. The [two-person team contribution record](../CONTRIBUTIONS.md) lists the members and responsibilities.

## Running programs

Use Python 3.11 or newer; no third-party packages are required:

```powershell
python -m nitlang examples/01_basics.nit
python -m nitlang examples/02_functions.nit
python -m nitlang examples/03_functional.nit
python -m nitlang examples/04_references.nit
python -m nitlang examples/05_desugaring.nit
python -m nitlang examples/06_objects.nit
python -m nitlang examples/07_inheritance.nit
python -m nitlang examples/08_exceptions.nit
python -m nitlang examples/09_vm.nit --vm
python -m nitlang examples/10_vm_trace.nit --bytecode
python -m nitlang examples/11_match.nit
python -m nitlang examples/12_integration.nit
python -m nitlang examples/13_pdf_examples.nit
python -m nitlang examples/14_vm_integration.nit --vm
python -m unittest -v
```

The CLI reads one UTF-8 source file. Both backends share `Source → Lexer → Parser → Surface AST → Desugaring → Core AST → Type Checker`. Without a flag, the checked core tree goes to the tree-walk interpreter. `--vm` adds `Compiler → Bytecode → VirtualMachine`; `--bytecode` compiles and lists instructions without executing them. Independent inspection modes are `--lexer` (`--tokens`), `--parser` (`--ast`), `--desugar` (`--core-ast`), and `--checker` (`--check`). Each prints its stage and stops, while `--vm-trace` executes the VM and displays the instruction and pre-instruction stack without ordinary program output. A syntax or type error prevents compilation/execution. Language errors go to standard error and return a nonzero exit code. The optional CLI modes are mutually exclusive.

## Bytecode VM subset

The VM supports primitive literals (`int`, `bool`, `string`), all existing
arithmetic and comparison operators, declarations, assignment, print, lexical
blocks, if/else, and while. The same desugaring pass makes range `for` and
short-circuit `and` available through these core constructs. Variable shadowing,
integer division toward zero, boolean print formatting, range scope, and evaluation
order match the interpreter within this subset.

Functions/calls, recursion, lambdas, closures, lists/map, references, classes,
objects, exceptions, and match expressions are outside the VM subset. A well-typed program containing
such nodes is rejected by the compiler with **Unsupported Feature**, including
unsupported code in unreachable branches. No source statements run before the
whole compilation succeeds, and the VM never falls back to the interpreter.
Syntax/type errors are diagnosed first by the shared front-end. Existing programs
using these features still run with the default interpreter.

Bytecode is an in-memory sequence of immutable `Instruction` records, with opcode,
optional operand, and optional source position. Jump operands are absolute,
zero-based instruction addresses. The VM has a program counter, operand stack,
and a stack of variable-scope dictionaries. `DEFINE` creates a current-scope
binding; `STORE` updates the nearest existing binding. It does not use the AST
or call the interpreter. The [instruction-set reference](bytecode.md) documents
all opcodes and a real source-to-output trace.

Malformed instruction records, operand shapes, and jump targets are checked before
execution. Stack underflow, invalid operand value types, undefined/duplicate
bindings, scope errors, type-changing STORE, and invalid HALT state are controlled
Runtime Errors. This is not a full control-flow verifier or termination checker.
Bytecode has no disk serialization format and there is no instruction-count limit.

## Values, variables, and scope

Primitive values have type `int`, `bool`, or `string`:

```nit
let age:int = 20
let active:bool = true
let name:string = "Ali"
let nextAge = age + 1
```

`let` requires an initializer. Its optional type annotation must match that value; without one, the value's type is used. `true` and `false` are distinct from integers. Strings use double quotes and support `\\`, `\"`, `\n`, and `\t` escapes.

Identifiers start with a letter or underscore and continue with letters, digits,
or underscores. Comments and semicolon statement separators are not supported.

Statements are separated by line breaks; blank lines are allowed. Braces create lexical child scopes. A block can shadow an outer name, but duplicate declarations in one scope are a type error. Assignment updates the nearest existing binding. Block-local declarations do not escape their block.

## Memory locations and references

An environment maps each **variable name** to a **memory location** represented
by a `Cell`. That cell holds the current **value**. Defining a variable allocates
a fresh cell; `=` updates an existing cell without changing its identity.
`let copy = a` creates a new cell containing the value read from `a`.
For primitive values, later updates to `copy` and `a` are independent.

A **reference value** contains an existing target cell:

```nit
let a = 10
let b:ref[int] = ref a
let alias = b
b := 20
print(a)
alias := 30
print(a)
```

This prints `20` and `30`. `ref a` captures the nearest lexical binding's cell,
not a copy of its current contents. Its operand must be a defined variable
(parentheses around the name are allowed), not a literal, call, or temporary
expression. `:=` requires a reference-valued target expression and a value
compatible with the target cell's type. The target is evaluated once before
the right-hand side, so an RHS that redirects the reference variable does not
change the location selected for that write.

`ref[T]` is the reference type annotation. References can be passed, returned,
stored in lists, captured, and nested. Reference types are invariant: their
target types must match exactly when references are assigned or passed.
In particular, `ref[list[never]]` is not a `ref[list[int]]`; annotate a variable
`list[int]` before taking its reference if typed writes will follow.

`r = ref other` changes the reference value stored in `r`'s own cell; existing
copies of the previous reference still point to its original target. `r := value`
changes the contents of the target cell. Passing a reference is still
call-by-value: reassigning the parameter does not reassign the caller's reference
variable, but writing through it changes the shared target.

References have no implicit dereference operation. Read the target through its
original variable or a closure capturing that variable. Printing a reference
displays `<reference>` without a host address; reference equality is not supported.
Locations remain alive while a closure or reference retains them. Python manages
their lifetime; there is no simulated RAM, explicit allocator, or language-level GC.

## Expressions and operators

Parentheses group expressions. Operators have this precedence, from highest to lowest:

| Precedence | Operators |
| --- | --- |
| 1 | Call `(...)` and member access `.` postfix |
| 2 | Prefix `ref` |
| 3 | `*`, `/` |
| 4 | `+`, `-` |
| 5 | `<`, `>`, `<=`, `>=` |
| 6 | `==`, `!=` |
| 7 | `and` |

Binary operators at one level group left to right. Arithmetic requires two integers. Relational comparisons require integers and return booleans. Equality requires matching primitive types. Integer division truncates toward zero; division by zero is a controlled runtime error. Integers have Python's arbitrary precision. Unary minus and boolean negation are not supported; `0 - 1` produces negative one.

Both operands of `and` must be `bool`. Its left operand is evaluated once;
the right operand is evaluated once only if the left value is true.
`false and (10 / 0 == 1)` is `false` without a runtime error. Both operands
are nevertheless checked statically: `false and 1` is a type error.

`print(value)` prints one value and a line break. Booleans are lowercase. Lists display with brackets and comma-separated values, for example `[2, 4, 6]`.

Object values print as `<ClassName object>`. Equality remains restricted to
matching primitive types; object identity/equality operators are not added.

## Range loops

```nit
for i in range(0, 5) {
    print(i)
}
```

This prints `0` through `4`. Ranges are **start-inclusive, end-exclusive** with
an implicit positive step of one. Both bounds must be integers. They are evaluated
exactly once, start then end, even if the range is empty. Start greater than or
equal to end produces no iterations. `range` is reserved syntax in `for`, not a
first-class built-in function; one-bound and three-bound variants are unsupported.

The loop variable is local to each iteration and receives a fresh cell holding
the current counter value. It does not escape the loop or overwrite an outer
variable of the same name. Bounds see the outer scope before the loop variable
exists. The user body is a nested block and can shadow that variable. Assigning
to the loop variable, including through a reference, does not change loop
progress. A closure or reference retaining it keeps that iteration's cell alive.
Nested loops have independent counters and scopes.

## Surface and Core AST

`For` and `And` are explicit surface nodes in `nitlang/nodes.py`.
`Desugarer` in `nitlang/desugar.py` recursively creates a core tree without
mutating the surface tree. Shared constructs keep their existing AST classes;
`CoreExpression` and `CoreStatement` exclude the sugar nodes. The transformation
visits function and lambda bodies, returns, conditions, lists, call arguments,
assignments, reference expressions, and nested blocks.

Conceptually, the loop above becomes the following core structure. Names
beginning with `$` exist only in generated ASTs and cannot be written in source:

```text
{
    let $index:int = 0
    let $end:int = 5
    while $index < $end do {
        let i:int = $index
        { print(i) }
        $index = $index + 1
    }
}
```

The real transformer generates distinct `$for_index_N` and `$for_end_N` names.
The only execution nodes needed for this lowering are existing declarations,
blocks, comparisons, `while`, arithmetic, and assignment.

`left and right` becomes `ConditionalExpression(left, right, false)`.
This is a general core conditional expression with a boolean condition and two
compatible value branches. The checker visits both branches; the interpreter
evaluates only the selected branch. There is no new surface conditional-expression
syntax. The interpreter has no execution cases for `For` or `And`; passing an
unlowered tree to the checker or interpreter reports that desugaring is required.
Only the two requested sugars are implemented; there is no `or` transformation.

## Functions and returns

Function parameters require type annotations. A return annotation is optional:

```nit
func add(a:int, b:int):int = {
    return a + b
}

func announce() = {
    print("ready")
}

print(add(10, 20))
announce()
```

A function without a return annotation gets its result type from its `return` statements. If it has no value returns, its result is `void`. Use `:void` when an explicit result annotation is wanted. A value-returning function must return a compatible value on every path; all returns must agree with its declared or inferred result type. `return` may appear inside nested blocks and conditionals and exits the current call.

Every call evaluates its callee and then its arguments from left to right before entering the function (eager, call-by-value). Each call has a new local environment containing its parameters. Assignment to a parameter only changes that call's binding.

`return` without an expression exits a `void` function immediately. Returns also
unwind loops and nested blocks. A call may stand alone as a statement, including
a call on a parenthesized function value such as `(lambda (x:int) -> x * 2)(5)`
or a returned function such as `makeAdder(5)(3)`. Other standalone expressions
are not statements. Object construction with `new ClassName(...)` may also stand
alone because its initializer can have effects.

Recursive functions work when they have an explicit return annotation:

```nit
func fact(n:int):int = {
    if n == 0 then {
        return 1
    } else {
        return n * fact(n - 1)
    }
}
```

An annotation is required for recursive calls because Phase 02 does not implement a general recursive type-inference algorithm.

## Function values, lambdas, and closures

Lambdas have annotated parameters and one expression body. They are values: they can be stored, passed to functions, and returned from functions.

```nit
let double = lambda (x:int) -> x * 2
print(double(5))

func apply(f:fn(int)->int, value:int):int = {
    return f(value)
}
print(apply(double, 5))
```

Function types use `fn(parameter-types)->result-type`; for example, `fn(int)->int`. Nested function types are allowed. Named functions and lambdas close over the lexical environment where they are created, not the caller's environment:

```nit
func makeAdder(x:int) = {
    return lambda (y:int) -> x + y
}

let addFive = makeAdder(5)
print(addFive(3))
```

The returned lambda retains the environment created for `makeAdder(5)`. Calling `makeAdder` again creates a separate environment, so each returned closure keeps its own captured `x`.

Bindings are resolved from declarations visible when the function is defined.
A declaration added later in an enclosing block cannot replace a captured
outer binding, even when it has the same name. Assignment to an already
captured binding remains visible; captures retain live bindings, not frozen
copies of their values. This applies to named inner functions as well as lambdas:

```nit
let x = 10
{
    let read = lambda () -> x
    let x = "local"
    print(read())
}
```

This prints `10`. The later local `x` is a different binding.

## Lists and `map`

List literals are homogeneous and may be nested. A list annotation uses `list[element-type]`; for example, `list[int]`. Empty lists may use such an annotation or be passed directly to `map`, whose function parameter supplies the element type:

```nit
let numbers = [1, 2, 3, 4]
let doubled = map(lambda (x:int) -> x * 2, numbers)
print(doubled)
print(map(lambda (x:int) -> x + 1, []))
```

`map` requires a one-parameter function and a list whose elements match that parameter type. It returns a new list in input order; on an empty list it returns `[]` without calling the function. This phase provides list construction, printing, and `map`; it does not add indexing, mutation, comprehensions, `filter`, `reduce`, or sorting.

## Pattern Matching extension

```nit
let x = 2
let result = match x {
    1 -> "one"
    2 -> "two"
    _ -> "other"
}
print(result)
```

This prints `two`. `match` is an expression and can occur in initializers,
assignments, returns, function arguments, lambda bodies, or larger expressions.
It evaluates its subject exactly once, tries patterns in source order, and
evaluates only the first matching arm's expression. Duplicate literal patterns
are allowed; the first one wins. A branch does not create pattern bindings.

The subject must be `int`, `bool`, or `string`. Patterns are literals of exactly
the subject's type or the wildcard `_`. Bool and int patterns are distinct.
Integer patterns may have a leading minus (`-12`); negative subject expressions
still use the existing arithmetic syntax, such as `0 - 12`. String literals use
the normal escapes. There are no variable, destructuring, nested, guarded, or ADT
patterns. A match expression can itself appear inside an arm expression.

Arms are separated by newlines, with optional blank lines. Each arm has the form
`pattern -> expression`; the expression may start on the following line. There
must be **exactly one wildcard arm, placed last**, even if all boolean values
are otherwise listed. This simple rule guarantees exhaustiveness without a
general coverage analysis. `_` is recognized as a wildcard only in the pattern
position; outside that position it remains an ordinary identifier.

Before execution, the checker validates all patterns and every arm, including
duplicate/unreachable literal arms. Every result must be a value, and result
types must be compatible through the existing structural join: matching primitive
types, compatible lists, a shared object ancestor, or matching function/reference
types. `void` arm results are rejected. No code runs to infer these types.

`Match` and `MatchArm` are explicit AST nodes. Match remains a core language
feature rather than a desugared library function. The existing Desugarer visits
the subject and every arm expression, so `and` and other nested expressions are
processed normally. The interpreter directly implements ordered, type-exact
matching and has a controlled fallback error for an unexhaustive AST if the
checker is bypassed. VM/listing modes report **Unsupported Feature** for Match.

## Explicit Lazy Evaluation extension

`lazy(expression)` constructs a suspended expression with a captured lexical
environment and static type `lazy[T]`, where `T` is the expression's type.
`force(value)` accepts a lazy value and returns `T`. The first successful force
evaluates the saved expression and caches the result; later forces reuse it.
Aliases share the cache. A failed evaluation may be retried if execution continues,
and cyclic forcing reports a controlled runtime error. The checker validates
the deferred expression immediately, including unused expressions and type
annotations. Ordinary function calls remain eager and call-by-value. Both
extensions are supported by the tree-walk interpreter; the VM reports unsupported
features for their AST nodes. See [extension design and tests](extensions.md).


Homogeneity is checked recursively. For example, `[[[]], [[1]]]` has type
`list[list[list[int]]]`; empty nested lists do not erase known element types.
Lists can contain function values with matching signatures. `map` is a reserved
built-in operation used directly at call sites; it is not a polymorphic function
value that can itself be stored or passed. Strings inside printed lists use the
same unquoted display as standalone strings, for example `[a, b]`.

## Type checking and errors

The checker runs before the interpreter and verifies variable assignment, function argument count and types, function return types, lambda and function-value signatures, list element types, `map`, and boolean conditions. An unannotated empty list has an internal bottom element type so it can be used with a typed `map` callback or a declared list type; this is not a general-purpose `Any` type.

The CLI distinguishes **Syntax Error**, **Type Error**, and **Runtime Error**,
plus **Unsupported Feature** for the bytecode subset. Errors include a source
line and column where available. An invalid program does not begin execution,
so it cannot print output before a later type error is found.

The checker also validates method and constructor arguments, declared fields and
field writes, nominal object compatibility, inheritance, exact override signatures,
string-only `throw` payloads, and the local string binding in `catch`. Both try
and handler bodies are checked even if no exception will be thrown.

## Classes, fields, and methods

```nit
class Point {
    let x:int
    let y:int
    func init(a:int, b:int) = {
        this.x = a
        this.y = b
    }
    func move(dx:int, dy:int) = {
        this.x = this.x + dx
        this.y = this.y + dy
    }
}
let p = new Point(2, 3)
p.move(1, 1)
print(p.x)
print(p.y)
```

This prints `3` and `4`. Class declarations are top-level and contain typed
fields without inline initializers and ordinary `func` methods. Classes must be
declared before use. Class names have a separate nominal type/construction
namespace; classes themselves are not first-class language values. Duplicate
class names or duplicate/conflicting member names are type errors.

`new` evaluates initializer arguments from left to right and creates an object
with fresh cells for all of its fields. Each field starts with a private
uninitialized marker. Reading it before assignment raises a controlled Runtime
Error rather than returning an arbitrary default. Field assignment requires a
declared field and a compatible value; it cannot replace a method. There is no
static definite-initialization analysis. `let q = p` copies the object handle,
so `q` and `p` share object state; separate `new` expressions create independent
state. Reassigning `q` does not reassign `p`.

Method access produces a bound function value retaining the receiver as `this`
and the method's lexical definition environment. `this` is available in methods
and closures defined in them, and is undefined outside that context. Detached
methods can be stored or passed to `map`; they retain the original receiver.
Method result annotations are optional and use the existing structural inference.
All method signatures are registered before bodies are checked; recursive and
forward method calls need an explicit result annotation when the result has not
yet been inferred. Constructor `init` has result `void`, whether annotated or
omitted, and can only be invoked through `new`.

Named class annotations are allowed in variables, fields, parameters, results,
lists, and references, for example `Point`, `list[Point]`, and `ref[Point]`.
The existing `ref` syntax still takes a variable, not a field expression.

## Single inheritance and dynamic dispatch

```nit
class Animal {
    func speak() = { print("...") }
}
class Dog extends Animal {
    func speak() = { print("Woof") }
}
let animal:Animal = new Dog()
animal.speak()
```

This prints `Woof`. A class has at most one parent, which must be a different,
previously declared class. Unknown parents, self-inheritance, and forward/cyclic
inheritance declarations fail statically; cycles cannot enter the runtime model.
Inherited fields keep their exact types and cannot be redeclared. Methods cannot
replace fields, and fields cannot replace methods. An overriding ordinary method
must preserve its entire parameter and result signature exactly; return covariance
and parameter variance are not supported.

If a child omits `init`, it inherits the nearest parent's initializer and its
argument signature. If no ancestor has `init`, `new C()` uses a default zero-argument
initializer that only allocates fields. A child's own `init` replaces the parent's
and may have different parameters; parent `init` is not called automatically.
The child must explicitly initialize any inherited fields it needs through
`this.field`. There is no `super` syntax. Uninitialized inherited fields retain the
same controlled-read error as local fields.

A child object can be assigned or passed where an ancestor object is expected,
including fields, function returns, and list elements; the reverse conversion is
rejected. List inference can find the nearest shared ancestor of object elements.
References remain invariant: `ref[Dog]` cannot become `ref[Animal]`, although a
cell already typed `Animal` can receive a `Dog` through a `ref[Animal]` write.
Function signatures remain invariant.

Runtime class records copy inherited field names and method entries and replace
overrides. Each instance points to its actual class record. Member lookup uses
that actual class's method table, so calls through parent-typed variables and
calls to overridden methods from inherited method bodies dispatch dynamically.
Static member access uses the declared type; child-only methods are inaccessible
through a parent-typed variable.

## String exceptions

```nit
func riskyOperation() = { throw "invalid value" }
try {
    riskyOperation()
} catch e {
    print(e)
}
```

This prints `invalid value`. `throw` accepts only a `string` payload. It stops
execution of subsequent statements and unwinds calls/blocks to the nearest active
`try` handler. `catch e` creates a local string variable in a fresh lexical scope;
try-block locals are not visible there. A handler can throw again, and an outer
handler then receives that exception. An uncaught throw becomes a controlled
Runtime Error with its source position and no Python traceback.

The runtime uses a private `_ThrownSignal`, distinct from `_ReturnSignal`.
`catch` handles only explicit NITLang throws; it does not intercept `return`,
division-by-zero errors, uninitialized-field errors, or internal Python exceptions.
Memory effects made before a throw are preserved; there is no rollback.
Constructors and methods propagate throws in the same way as ordinary functions.
There is no exception hierarchy, `finally`, checked exceptions, or exception object
type beyond the string payload.

A value-returning function can terminate a path by throwing. Structural return
analysis considers `return` and `throw` terminating and requires both try and catch
paths to terminate when that construct proves total exit. Inference for a function
with no value returns, even a throw-only function, remains `void` unless annotated.

Recursion uses the Python host stack. Exceeding its available depth produces a
controlled **Runtime Error** (`maximum call depth exceeded`) without a Python
traceback. There is no tail-call optimization or fixed portable recursion depth.

## Implementation outline and remaining scope

The lexer produces positioned tokens; the recursive-descent parser builds explicit AST nodes. The type checker uses parent-linked environments to track values and signatures. The tree-walk interpreter uses the existing parent-linked `Environment` for both lexical lookup and closures: a function value stores its definition environment, and each invocation creates a local child. A private return signal unwinds nested blocks to the matching function call.

`Environment.capture()` copies the visible name-to-cell mappings in each enclosing
scope and shares the cells themselves. Lookups and assignments therefore
agree with the checker's declaration order while still observing updates to
existing bindings. A named function captures its own binding after registration,
which permits annotated self-recursion. Declarations are checked in source order;
forward references and mutually recursive declarations are not supported.

Phase 05 added only the required bytecode subset. Phase 06 adds Pattern Matching;
formal-semantics and Hoare-logic documentation are now provided separately. The explicit
Phase 04 request included exceptions along with OOP. No metaclasses, access
modifiers, interfaces, abstract classes, multiple inheritance, or extra object
features are implemented. Function type inference is structural, not Hindley–Milner;
recursive functions need explicit return annotations.

Return-path analysis is deliberately conservative: a loop alone does not prove
that a value-returning function must return, even if its condition is `true`.
Function type signatures must match structurally; subtyping is nominal for
object classes only, without general variance or polymorphic type inference.
See [the Persian completion report](phase-02-report.fa.md)
for the executed checks and actual outputs.

The [Persian Phase 03 report](phase-03-report.fa.md) records memory and
desugaring tests, actual sample outputs, implementation files, and commits.

The [Persian Phase 04 report](phase-04-report.fa.md) lists all current interpreter
features, the page 9 type-checking requirements, PDF examples, actual outputs,
tests, commits, and remaining limitations.

The [Persian Phase 05 report](phase-05-report.fa.md) records the actual VM runs,
bytecode, trace, backend comparisons, tests, and commits.

The [requirements checklist](requirements-checklist.md) maps PDF requirements
to code, test IDs, executable samples, status, and limitations. The
[Persian Phase 06 report](phase-06-report.fa.md) records the individual-project
assumption, extension design, integration results, and remaining requirements.
