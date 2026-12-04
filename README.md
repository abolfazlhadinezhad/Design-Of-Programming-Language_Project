# NITLang

NITLang is a small educational language implemented in Python 3.11+ using only the standard library. The project provides a shared front-end, surface-to-core desugaring, a static type checker, and two execution backends. The default tree-walk interpreter supports variables, control flow, functions, recursion, lambdas, lexical closures, lists, `map`, memory cells, typed references, classes, single inheritance, dynamic method dispatch, string exceptions, and literal pattern matching. The bytecode VM supports the required primitive-value, arithmetic, comparison, variable, print, and control-flow subset. Range `for` loops and short-circuit `and` are lowered into core constructs. See the [language specification](docs/language-spec.md) and the final [Persian academic report](docs/report.pdf).

## Prerequisites and clone

Language execution and all language tests need only **Python 3.11+** and its
standard library; no `pip install` is needed. Verification was performed on
Windows with Python 3.13.13. The following commands use PowerShell-compatible syntax:

```powershell
git clone https://github.com/abolfazlhadinezhad/Design-Of-Programming-Language_Project.git
cd Design-Of-Programming-Language_Project
python --version
```

## Run programs

Run a source file from the repository root:

```powershell
python -m nitlang examples/01_basics.nit
python -m nitlang examples/02_functions.nit
python -m nitlang examples/03_functional.nit
python -m nitlang examples/04_references.nit
python -m nitlang examples/05_desugaring.nit
python -m nitlang examples/06_objects.nit
python -m nitlang examples/07_inheritance.nit
python -m nitlang examples/08_exceptions.nit
python -m nitlang examples/09_vm.nit
python -m nitlang examples/10_vm_trace.nit
python -m nitlang examples/11_match.nit
python -m nitlang examples/12_integration.nit
python -m nitlang examples/13_pdf_examples.nit
python -m nitlang examples/14_vm_integration.nit --vm
python -m nitlang examples/15_hoare_assignment.nit
python -m nitlang examples/16_hoare_loop.nit --vm
python -m nitlang examples/17_semantics.nit
```

Run the supported subset on the VM, or list bytecode without executing it:

```powershell
python -m nitlang examples/09_vm.nit --vm
python -m nitlang examples/10_vm_trace.nit --bytecode
```

VM and listing modes reject out-of-subset features with **Unsupported Feature**;
they never fall back to the tree-walk interpreter. `--vm` and `--bytecode` are
mutually exclusive. See the [instruction set and execution trace](docs/bytecode.md).

Run the test suite:

```powershell
python -m unittest -v
python -m unittest discover -v
```

The recorded final verification has **278 passing test methods, zero failures,
and zero errors**. All 17 examples run on the interpreter; the six suitable
examples also run on the VM with matching output. Actual logs are in
[docs/figures](docs/figures/verification.json). These are real text outputs,
not fabricated terminal screenshots.

## Syntax example

```nit
func makeAdder(x:int) = {
    return lambda (y:int) -> x + y
}
let addFive = makeAdder(5)
print(addFive(3))

let label = match 2 {
    1 -> "one"
    2 -> "two"
    _ -> "other"
}
print(label)
```

This prints `8` and `two`. Pattern Matching is the selected advanced extension:
the subject runs once, only the first matching arm executes, and exactly one
final wildcard is required. Every arm is statically checked.

## Repository layout and documentation

```text
nitlang/       lexer, parser, AST, checker, desugarer, interpreter, compiler, VM
tests/         unittest suite and integration tests
examples/      runnable .nit programs, including semantics and Hoare examples
docs/          language specification, formal rules, proofs, report and guide
docs/figures/  editable SVG diagrams and actual execution/PDF-review evidence
docs/scripts/  optional report and verification tools
font/          README and local licensed IRANSansX files (raw fonts ignored)
```

- [Academic report, Persian PDF](docs/report.pdf) — 24 reviewed A4 pages.
- [Formal semantics](docs/formal-semantics.md) — four operational rules and a pure-expression denotation.
- [Hoare logic](docs/hoare-logic.md) — assignment and a loop with invariant/termination reasoning.
- [Requirements checklist](docs/requirements-checklist.md) — code, test, sample and actual limitation per PDF requirement.
- [Presentation preparation](docs/presentation-guide.md) — for study before the session; AI use during presentation is prohibited by the course specification.
- [Report source](docs/report-source.html) and [reproduction instructions](docs/report-build.md).

## Actual limitations and publication

- VM rejects functions, lists/map, references, OOP, exceptions and match; it never
  falls back to the interpreter. The default backend supports those features.
- Parameters need annotations; recursive/forward result inference is limited.
  Classes are top-level, parents must precede children, and there is no `super`.
- Lists have construction, printing and map, without indexing or element mutation.
  References are invariant; `ref` accepts a variable, not a field expression.
- There is no general unary minus, comments, `finally`, GC extension, generic
  system, optimizer or proof engine. Match subjects are primitive values.
- Team size is unconfirmed and assumed individual, so there is one selected
  extension. A confirmed two-person team would need a second extension and real
  contribution details. Student name/ID are intentionally blank on the cover.
- Raw font files and the supplied `docs/PROJECT.pdf` stay local: no public
  redistribution grant was supplied. They are not deleted. See [font/README.md](font/README.md).
- The public PDF uses IRANSansX-rendered outlined artwork and contains no font
  programs. PDF text is not selectable; editable/searchable HTML and Markdown
  sources are retained. Rebuilding requires your own licensed fonts and the
  optional document tools, not additional language runtime dependencies.

Both backends share `Source → Lexer → Parser → Surface AST → Desugaring → Core AST → Type Checker`. The default path then interprets the core tree; `--vm` compiles and executes bytecode. The whole program is checked before execution, including branches skipped by short-circuit evaluation. Language errors are reported with a nonzero exit code and without a Python traceback. See the language specification for supported syntax, type annotations, and current limitations.

The Persian [Phase 02 completion report](docs/phase-02-report.fa.md) records the
implemented features, regression fixes, test commands, actual sample outputs,
environment and closure behavior, commits, and remaining limitations.

The Persian [Phase 03 report](docs/phase-03-report.fa.md) explains memory
locations, references, loop scope, both surface-to-core transformations, actual
sample outputs, tests, commits, and the scope of this phase.

The Persian [Phase 04 report](docs/phase-04-report.fa.md) records the interpreter
feature matrix, object and exception models, static checks, PDF examples,
actual outputs, test results, commits, and limitations at that stage.

The Persian [Phase 05 report](docs/phase-05-report.fa.md) records the VM subset,
actual bytecode, PC/stack trace, backend comparisons, tests, and commits.

Phase 06 adds Pattern Matching as the single selected advanced extension. No
explicit team size is recorded, so the project is **assumed individual**; lazy
evaluation is not implemented. See the [Phase 06 report](docs/phase-06-report.fa.md)
and [requirements checklist](docs/requirements-checklist.md). The historical
Phase 06 report records the then-pending documentation; final formal semantics,
Hoare examples and the reviewed PDF are now included. Group identity and human
presentation requirements remain explicitly unconfirmed.
