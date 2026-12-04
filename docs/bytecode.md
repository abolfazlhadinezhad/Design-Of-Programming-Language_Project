# NITLang bytecode and stack VM

The Phase 05 VM implements the required subset from `PROJECT.pdf`, pages 11–12.
The default tree-walk interpreter is retained. Both execution paths share the
lexer, parser, desugaring, and static type checker. The compiler accepts the
checked core AST and emits immutable `Instruction` records; it does not execute
source nodes. `VirtualMachine` imports neither AST nodes nor the interpreter.

## Running

```powershell
python -m nitlang examples/09_vm.nit
python -m nitlang examples/09_vm.nit --vm
python -m nitlang examples/10_vm_trace.nit --bytecode
```

No flag selects the interpreter. `--vm` compiles and executes; `--bytecode`
compiles and displays instructions only. These flags are mutually exclusive.
Listing a program containing division by zero is allowed when it is otherwise
well typed: listing mode does not execute the division.

The compiler rejects functions, calls, recursion, lambdas, closures, lists/map,
references, objects/classes, exceptions, and match expressions with **Unsupported Feature**.
It checks every statement/branch for support and never silently falls back.
The shared front-end diagnoses syntax/type errors before compilation.

## Instruction representation

`Instruction(opcode, operand=None, line=None, column=None)` is defined in
`nitlang/bytecode.py`, with the `OpCode` enum. The optional source position
preserves diagnostics, including the location of a division by zero.
Bytecode is an in-memory instruction list, not a serialized binary file.

Addresses in listings and jump operands are **absolute instruction indices,
starting at zero**, not byte offsets. A listing prints a four-digit address,
opcode, and Python `repr` of the operand when present. Thus strings are quoted
and escaped, and boolean constants appear as `True`/`False` in listings. VM
program output still uses source-language `true`/`false`.

## Instruction set

Stack top is at the **right**. `S` is the unchanged lower portion of the stack;
`a` is the left operand and `b` is the right operand. Every non-jump instruction
advances the PC to the next instruction; HALT terminates execution.

| Opcode | Purpose | Operand | Stack effect | Example instruction |
| --- | --- | --- | --- | --- |
| `PUSH_CONST` | Push a primitive constant | int, bool, or string | `S → S, value` | `PUSH_CONST 7` |
| `LOAD` | Read nearest visible variable | nonempty name string | `S → S, value` | `LOAD 'x'` |
| `DEFINE` | Create a fresh current-scope variable | nonempty name string | `S, value → S` | `DEFINE 'x'` |
| `STORE` | Update nearest existing variable | nonempty name string | `S, value → S` | `STORE 'x'` |
| `ADD` | Integer addition | none | `S, a, b → S, a+b` | `ADD` on `2, 3` produces `5` |
| `SUB` | Integer subtraction | none | `S, a, b → S, a-b` | `SUB` on `7, 2` produces `5` |
| `MUL` | Integer multiplication | none | `S, a, b → S, a*b` | `MUL` on `2, 3` produces `6` |
| `DIV` | Integer division, truncating toward zero | none | `S, a, b → S, trunc(a/b)` | `DIV` on `-7, 2` produces `-3` |
| `EQ` | Same-type primitive equality | none | `S, a, b → S, a==b` | `EQ` on `3, 3` produces `True` |
| `NE` | Same-type primitive inequality | none | `S, a, b → S, a!=b` | `NE` on `'a', 'b'` produces `True` |
| `LT` | Integer less than | none | `S, a, b → S, a<b` | `LT` on `2, 3` produces `True` |
| `GT` | Integer greater than | none | `S, a, b → S, a>b` | `GT` on `3, 2` produces `True` |
| `LE` | Integer less than or equal | none | `S, a, b → S, a<=b` | `LE` on `2, 2` produces `True` |
| `GE` | Integer greater than or equal | none | `S, a, b → S, a>=b` | `GE` on `3, 2` produces `True` |
| `JUMP` | Set PC unconditionally | valid instruction index | `S → S` | `JUMP 2` |
| `JUMP_IF_FALSE` | Pop bool; jump if false, otherwise continue | valid instruction index | `S, condition → S` | `JUMP_IF_FALSE 10` |
| `PRINT` | Print a value and newline | none | `S, value → S` | `PRINT` on `True` prints `true` |
| `ENTER_SCOPE` | Push an empty variable scope | none | `S → S` | `ENTER_SCOPE` before block declarations |
| `EXIT_SCOPE` | Discard current local scope | none | `S → S` | `EXIT_SCOPE` after a block |
| `HALT` | Stop; require empty stack and only global scope | none | `[] → []` | `HALT` |

There is no `POP`: all supported statement forms consume their expression
results through DEFINE, STORE, PRINT, or conditional jumps. Calls and standalone
value-producing call statements are outside the subset. `DEFINE`, `STORE`,
and the scope pair are distinct so an inner declaration can shadow an outer
variable while assignment can still update the nearest enclosing binding.

## Compilation and execution

- Expressions compile left operand first, then right operand, then the operator.
- A block emits ENTER_SCOPE, its statements, and EXIT_SCOPE. While bodies enter
  a fresh scope on every iteration, matching the interpreter.
- If/else emits a conditional jump around the then block and an unconditional
  jump around the else block. Placeholders are patched to final instruction indices.
- While records the condition address, emits a false exit jump, compiles the body,
  emits a back jump, and patches the exit target.
- `for` has already become scoped declarations and a while; `and` has already
  become a core conditional expression. The compiler has no separate sugar
  implementation. Conditional expressions use two jumps and leave one branch value.
- Compilation finishes with HALT before any VM execution starts.

The VM fetch/decode/execute loop keeps `pc`, `stack`, `scopes`, and its instruction
list. Primitive values are stored directly in scope dictionaries; reference cells
are unnecessary because references and closures are outside this backend's subset.
STORE preserves the stored primitive type. Integer DIV uses integer arithmetic
without float conversion, preserving large values and truncation toward zero.

## Complete real example

Source in `examples/10_vm_trace.nit`:

```nit
let x = 2
print(x + 3)
```

The shared front-end produces this core AST (actual dataclass representation):

```text
[Let(name='x',
     annotation=None,
     initializer=Literal(value=2, line=1, column=9),
     line=1,
     column=1),
 Print(value=Binary(left=Variable(name='x', line=2, column=7),
                    operator='+',
                    right=Literal(value=3, line=2, column=11),
                    line=2,
                    column=9),
       line=2,
       column=1)]
```

Actual compiler output from `python -m nitlang examples/10_vm_trace.nit --bytecode`:

```text
0000 PUSH_CONST 2
0001 DEFINE 'x'
0002 LOAD 'x'
0003 PUSH_CONST 3
0004 ADD
0005 PRINT
0006 HALT
```

The optional VM `trace` callback receives the PC, current instruction, and an
immutable snapshot of the stack **before** that instruction executes. A real run
of the instructions above records:

| PC before execution | Instruction | Stack before execution | Action |
| --- | --- | --- | --- |
| 0 | `PUSH_CONST 2` | `[]` | Push 2 |
| 1 | `DEFINE 'x'` | `[2]` | Pop 2 into global x |
| 2 | `LOAD 'x'` | `[]` | Push x's value, 2 |
| 3 | `PUSH_CONST 3` | `[2]` | Push 3 |
| 4 | `ADD` | `[2, 3]` | Pop operands and push 5 |
| 5 | `PRINT` | `[5]` | Pop and print 5 |
| 6 | `HALT` | `[]` | Stop with balanced scopes |

Actual output for both the interpreter and VM is:

```text
5
```

At the end, the operand stack is `[]` and scopes are `[{'x': 2}]`.
`tests/test_vm.py` checks this exact trace from actual execution rather than
producing a precomputed trace inside the VM.

## Invalid bytecode and limits

Before execution, the VM checks instruction records, enum opcodes, operand types,
jump bounds, and the final HALT. During execution it checks stack depth, arithmetic
types, boolean jump conditions, name lookup, duplicate definitions, STORE type
compatibility, scope balance, and final empty-stack state. Errors are controlled
Runtime Errors; division by zero preserves the source location. This is not a
full static verifier of bytecode control-flow paths.

There are no VM functions, object instructions, reference operations, exceptions,
disk bytecode format, optimizer, debugger CLI, or instruction-count limit.
A valid infinite source loop remains infinite. Later-phase semantics and advanced
extensions are not part of this work.
