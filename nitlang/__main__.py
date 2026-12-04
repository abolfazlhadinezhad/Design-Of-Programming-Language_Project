"""Run a NITLang source file with ``python -m nitlang FILE.nit``."""

import sys
from pathlib import Path

from .checker import TypeChecker
from .desugar import Desugarer
from .errors import NITLangError
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser


def main(arguments: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if arguments is None else arguments
    if len(arguments) != 1:
        print("usage: python -m nitlang FILE.nit", file=sys.stderr)
        return 2

    path = Path(arguments[0])
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as error:
        print(f"nitlang: cannot read '{path}': {error.strerror or error}", file=sys.stderr)
        return 2
    except UnicodeError:
        print(f"nitlang: '{path}' is not valid UTF-8 source text", file=sys.stderr)
        return 2

    try:
        tokens = Lexer(source).scan_tokens()
        surface = Parser(tokens).parse()
        program = Desugarer().desugar(surface)
        TypeChecker().check(program)
        Interpreter().run(program)
    except NITLangError as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
