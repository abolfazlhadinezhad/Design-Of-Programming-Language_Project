# NITLang

NITLang is a small educational language implemented in Python 3.11+ using only the standard library. Phases 01–06 provide a shared front-end, surface-to-core desugaring, a static type checker, and two execution backends. The default tree-walk interpreter supports variables, control flow, functions, recursion, lambdas, lexical closures, lists, `map`, memory cells, typed references, classes, single inheritance, dynamic method dispatch, string exceptions, and literal pattern matching. The bytecode VM supports the required primitive-value, arithmetic, comparison, variable, print, and control-flow subset. Range `for` loops and short-circuit `and` are lowered into core constructs. The implemented syntax and design choices are described in [docs/language-spec.md](docs/language-spec.md).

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
```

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
and [requirements checklist](docs/requirements-checklist.md). The checklist
distinguishes verified runtime features from pending formal semantics, Hoare
logic, and final-delivery requirements; the full PDF project is not declared done.
