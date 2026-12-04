# NITLang language specification — Phases 01 and 02

This document describes the implemented subset of `docs/PROJECT.pdf`. The PDF remains authoritative for the complete course project. Features beyond Phases 01 and 02 are not implemented here.

## Running programs

Use Python 3.11 or newer; no third-party packages are required:

```powershell
python -m nitlang examples/01_basics.nit
python -m nitlang examples/02_functions.nit
python -m nitlang examples/03_functional.nit
python -m unittest -v
```

The CLI reads one UTF-8 source file. It lexes and parses the whole file, checks all declarations, calls, and expressions, then starts interpretation. A syntax or type error prevents program execution. Language errors go to standard error and return a nonzero exit code.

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

## Expressions and operators

Parentheses group expressions. Operators have this precedence, from highest to lowest:

| Precedence | Operators |
| --- | --- |
| 1 | `*`, `/` |
| 2 | `+`, `-` |
| 3 | `<`, `>`, `<=`, `>=` |
| 4 | `==`, `!=` |

Operators at one level group left to right. Arithmetic requires two integers. Relational comparisons require integers and return booleans. Equality requires matching primitive types. Integer division truncates toward zero; division by zero is a controlled runtime error. Integers have Python's arbitrary precision. There are no unary operators in this subset; `0 - 1` produces negative one.

`print(value)` prints one value and a line break. Booleans are lowercase. Lists display with brackets and comma-separated values, for example `[2, 4, 6]`.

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
are not statements.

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

Homogeneity is checked recursively. For example, `[[[]], [[1]]]` has type
`list[list[list[int]]]`; empty nested lists do not erase known element types.
Lists can contain function values with matching signatures. `map` is a reserved
built-in operation used directly at call sites; it is not a polymorphic function
value that can itself be stored or passed. Strings inside printed lists use the
same unquoted display as standalone strings, for example `[a, b]`.

## Type checking and errors

The checker runs before the interpreter and verifies variable assignment, function argument count and types, function return types, lambda and function-value signatures, list element types, `map`, and boolean conditions. An unannotated empty list has an internal bottom element type so it can be used with a typed `map` callback or a declared list type; this is not a general-purpose `Any` type.

The CLI distinguishes **Syntax Error**, **Type Error**, and **Runtime Error**. Errors include a source line and column where available. An invalid program does not begin execution, so it cannot print output before a later type error is found.

Recursion uses the Python host stack. Exceeding its available depth produces a
controlled **Runtime Error** (`maximum call depth exceeded`) without a Python
traceback. There is no tail-call optimization or fixed portable recursion depth.

## Implementation outline and remaining scope

The lexer produces positioned tokens; the recursive-descent parser builds explicit AST nodes. The type checker uses parent-linked environments to track values and signatures. The tree-walk interpreter uses the existing parent-linked `Environment` for both lexical lookup and closures: a function value stores its definition environment, and each invocation creates a local child. A private return signal unwinds nested blocks to the matching function call.

`Environment.capture()` retains the names visible in each enclosing scope and
shares the underlying binding dictionaries. Lookups and assignments therefore
agree with the checker's declaration order while still observing updates to
existing bindings. A named function captures its own binding after registration,
which permits annotated self-recursion. Declarations are checked in source order;
forward references and mutually recursive declarations are not supported.

Phase 02 does not implement references, mutation through references, desugaring, classes, exceptions, bytecode/VM, or advanced extensions. Function type inference is structural, not Hindley–Milner; recursive functions need explicit return annotations.

Return-path analysis is deliberately conservative: a loop alone does not prove
that a value-returning function must return, even if its condition is `true`.
Function type signatures must match structurally; there is no general subtype
or polymorphic type inference. See [the Persian completion report](phase-02-report.fa.md)
for the executed checks and actual outputs.
