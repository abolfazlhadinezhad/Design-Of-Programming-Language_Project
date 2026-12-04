# NITLang language specification — Phase 01

This document describes the implemented Phase 01 subset, based on `docs/PROJECT.pdf`. The PDF remains the authority for the complete course project. Features outside this subset are planned for later phases and are not implemented here.

## Running a program

Use Python 3.11 or newer; no third-party packages are needed:

```powershell
python -m nitlang examples/01_basics.nit
python -m unittest -v
```

The CLI reads UTF-8 source text from one file. It lexes and parses the whole file, checks the resulting program's types, then runs it. A syntax or type error prevents all program execution. Language errors go to standard error and return a nonzero exit code.

## Values and variables

The available value types are `int`, `bool`, and `string`:

```nit
let age:int = 20
let active:bool = true
let name:string = "Ali"
let nextAge = age + 1
```

`let` declarations require an initializer. A type annotation may be included; otherwise the initializer's type determines the variable's type. A variable's type cannot change later. `true` and `false` are booleans and are distinct from integers, even though Python treats `bool` as an integer subtype internally.

Strings use double quotes. The supported escapes are `\\`, `\"`, `\n`, and `\t`; a string cannot span source lines. Identifiers start with a letter or underscore and may then contain letters, digits, or underscores.

## Statements, blocks, and scope

Statements are separated by line breaks. Blank lines are allowed. A semicolon or source comment is not part of the Phase 01 syntax. Braces form a block and may contain declarations, assignments, printing, conditionals, loops, or nested blocks:

```nit
let x = 1
{
    let x = 2
    print(x)
}
print(x)
```

Each block has a lexical child scope. A declaration can shadow a name from an outer scope, but a duplicate declaration in the same scope is a type error. Assignment updates the nearest existing binding, so an assignment inside a block can update an outer variable when the block has not shadowed it. A block's local declarations do not escape that block.

Assignment uses `name = expression`. The variable must already be defined and the new value must have the same type.

## Expressions and operators

Parentheses group expressions. Operators are ordered from highest to lowest precedence as follows:

| Precedence | Operators |
| --- | --- |
| 1 | `*`, `/` |
| 2 | `+`, `-` |
| 3 | `<`, `>`, `<=`, `>=` |
| 4 | `==`, `!=` |

Operators at the same level group left to right. Unary operators are not included in this subset; for example, `0 - 1` produces negative one.

Arithmetic operators require two `int` operands and produce an `int`. Integer division truncates toward zero, so `7 / 2` is `3` and `(0 - 7) / 2` is `-3`. Integers have Python's arbitrary precision. Division by zero produces a controlled runtime error.

Relational comparisons (`<`, `>`, `<=`, `>=`) require two integers and produce a boolean. Equality operators (`==`, `!=`) require operands of the same primitive type and produce a boolean. Strings are not concatenated with `+`; booleans cannot be used as integers. There are no boolean `and` or `or` operators in Phase 01.

## Control flow and printing

`print` writes one value followed by a line break. Booleans print as lowercase `true` or `false`; strings print without their surrounding quotes.

Conditions must have type `bool`. `else` is optional:

```nit
if age >= 18 then {
    print("adult")
} else {
    print("minor")
}

let count = 0
while count < 3 do {
    count = count + 1
}
print(count)
```

An `if` or `while` body is a block with its own lexical scope. Each loop iteration gets a fresh block scope; assignments can still update bindings in a surrounding scope.

## Errors and implementation outline

The implementation reports three kinds of program errors:

- **Syntax Error** — invalid tokens or malformed syntax, reported with a line and column where available.
- **Type Error** — incompatible initialization or assignment, invalid operand types, a non-boolean condition, a duplicate local declaration, or an undefined identifier.
- **Runtime Error** — a runtime failure such as division by zero.

The lexer makes positioned tokens, the recursive-descent parser builds small AST node classes, and the type checker tracks types in parent-linked lexical environments. Only after that check succeeds does the tree-walk interpreter evaluate the AST using parent-linked value environments. Keeping these stages separate makes the front end and runtime straightforward to explain and extend in later project phases.

Phase 01 does not implement user-defined functions, lists, references, desugaring, classes, exceptions, bytecode, or advanced extensions.
