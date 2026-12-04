# NITLang

NITLang is a small educational language implemented in Python 3.11+ using only the standard library. Phases 01–04 provide a lexer, recursive-descent parser, surface-to-core desugaring, a static type checker, and a tree-walk interpreter with variables, control flow, functions, recursion, lambdas, lexical closures, lists, `map`, memory cells, typed references, classes, single inheritance, dynamic method dispatch, and string exceptions. Range `for` loops and short-circuit `and` are lowered into core constructs. The implemented syntax and design choices are described in [docs/language-spec.md](docs/language-spec.md).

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
```

Run the test suite:

```powershell
python -m unittest -v
```

The CLI uses `Source → Lexer → Parser → Surface AST → Desugaring → Core AST → Type Checker → Interpreter`. It checks the entire program's syntax and types before executing it, including branches skipped by short-circuit evaluation. Syntax, type, and runtime errors are reported with a nonzero exit code and without a Python traceback. See the language specification for supported syntax, type annotations, and current limitations.

The Persian [Phase 02 completion report](docs/phase-02-report.fa.md) records the
implemented features, regression fixes, test commands, actual sample outputs,
environment and closure behavior, commits, and remaining limitations.

The Persian [Phase 03 report](docs/phase-03-report.fa.md) explains memory
locations, references, loop scope, both surface-to-core transformations, actual
sample outputs, tests, commits, and the scope of this phase.

The Persian [Phase 04 report](docs/phase-04-report.fa.md) records the interpreter
feature matrix, object and exception models, static checks, PDF examples,
actual outputs, test results, commits, and limitations. There is no VM yet.
