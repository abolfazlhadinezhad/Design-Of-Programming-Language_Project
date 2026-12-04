# NITLang

NITLang is a small educational language implemented in Python 3.11+ using only the standard library. Phases 01 and 02 provide a lexer, recursive-descent parser and AST, a static type checker, and a tree-walk interpreter with variables, control flow, functions, recursion, lambdas, lexical closures, lists, and `map`. The implemented syntax and design choices are described in [docs/language-spec.md](docs/language-spec.md).

Run a source file from the repository root:

```powershell
python -m nitlang examples/01_basics.nit
python -m nitlang examples/02_functions.nit
python -m nitlang examples/03_functional.nit
```

Run the test suite:

```powershell
python -m unittest -v
```

The CLI checks the entire program's syntax and types before executing it. Syntax, type, and runtime errors are reported with a nonzero exit code and without a Python traceback. See the language specification for supported syntax, type annotations, and current limitations.

The Persian [Phase 02 completion report](docs/phase-02-report.fa.md) records the
implemented features, regression fixes, test commands, actual sample outputs,
environment and closure behavior, commits, and remaining limitations.
