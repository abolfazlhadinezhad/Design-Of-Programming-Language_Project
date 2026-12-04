"""Run a NITLang source file with ``python -m nitlang FILE.nit``."""

import argparse
import sys
from pathlib import Path

from .checker import TypeChecker
from .bytecode import disassemble
from .compiler import Compiler
from .desugar import Desugarer
from .errors import NITLangError
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser
from .vm import VirtualMachine


def main(arguments: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if arguments is None else arguments
    parser = argparse.ArgumentParser(prog="python -m nitlang")
    parser.add_argument("source", metavar="FILE.nit", type=Path)
    backend = parser.add_mutually_exclusive_group()
    backend.add_argument("--vm", action="store_true", help="execute the supported subset on the bytecode VM")
    backend.add_argument("--bytecode", action="store_true", help="show compiled bytecode without executing it")
    try:
        options = parser.parse_args(arguments)
    except SystemExit as exit_status:
        return exit_status.code

    path = options.source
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
        if options.vm or options.bytecode:
            instructions = Compiler().compile(program)
            if options.bytecode:
                print(disassemble(instructions))
            else:
                VirtualMachine().run(instructions)
        else:
            Interpreter().run(program)
    except NITLangError as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
