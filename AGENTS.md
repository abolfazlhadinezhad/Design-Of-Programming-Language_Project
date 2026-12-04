# NITLang project guidance

## Permanent project rules

- Treat `docs/PROJECT.pdf` as the authoritative language and project specification. Match its syntax and examples where defined; consult the relevant PDF pages before implementing a feature.
- Implement only features required for the active phase. Do not start later phases without an explicit request.
- Keep NITLang an educational language: favor readable code, clear explanations, and the simplest design that meets the specification. Avoid unnecessary patterns, layers, dependencies, and abstractions.
- Do not add a web interface, GUI, API, database, Docker setup, or unrelated features.
- Never hard-code example or test outputs. Tests and samples must run through the actual language implementation.
- Do not fabricate test results, output, screenshots, or reports.
- Preserve existing user changes, repository history, branch structure, and remotes. Never use `git reset --hard`, force-push, or rewrite history.
- Keep commits small and logical. After checking and testing a change, make a separate commit with a short, meaningful English message. Never commit temporary files, caches, virtual environments, credentials, or sensitive data.
- Do not push during Phases 01–06. A final push to `origin/main` belongs to Phase 07.
- Use Python 3.11+ and its standard library for a new implementation; use `unittest` for tests. Preserve an existing suitable implementation rather than rewriting it without cause.
- Keep the `font/` directory in place. If Persian text is rendered into an image or PDF, use the project's IRANSansX font and respect its distribution license.

## Seven-phase roadmap

This roadmap records the intended project progression from `docs/PROJECT.pdf`; it does not authorize work on a later phase. Implement a phase only when requested.

1. **Core language** — lexer, parser and AST; `int`, `bool`, and `string`; operators; variables and lexical scope; conditionals, loops, and printing; an initial static type checker; CLI, tests, sample, and basic documentation.
2. **Functions and functional values** — functions, calls, recursion, lambdas, closures, lists, and higher-order operations such as `map`; add reference and mutation behavior as specified.
3. **Language transformations and type-system growth** — surface-to-core desugaring (including a higher-level loop), further static checks, and a separately tested advanced extension selected for the project.
4. **Object-oriented features** — classes, objects, initialization, single inheritance, method overriding, and dynamic dispatch.
5. **Exceptions and evaluation behavior** — `try`/`catch`/`throw`, controlled runtime errors, and the specified eager call-by-value behavior.
6. **Virtual machine and semantics** — a compiler and VM for the required bytecode subset, plus the requested operational and denotational semantics and Hoare-logic examples.
7. **Project completion** — integrate and test required features, document design decisions and limitations, prepare the final project report, and perform the requested final push to `origin/main`.

## Phase 01 scope

Implement only the core language and explicit Phase 01 requirements. Where the PDF leaves a decision open, choose the simplest behavior consistent with its examples and document that choice in `docs/language-spec.md`. Do not implement later-roadmap features such as user-defined functions, lambdas, lists, references, desugaring, classes, exceptions, bytecode, or extensions in this phase.
