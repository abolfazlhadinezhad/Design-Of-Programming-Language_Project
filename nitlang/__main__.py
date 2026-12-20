"""Run a NITLang source file with ``python -m nitlang FILE.nit``."""

import argparse
import sys
from pathlib import Path
from pprint import pprint

from .checker import TypeChecker
from .bytecode import disassemble
from .compiler import Compiler
from .desugar import Desugarer
from .errors import NITLangError
from .interpreter import Interpreter
from .lexer import Lexer
from .parser import Parser
from .vm import VirtualMachine


def _show_tokens(tokens):
    print(f"{'LINE:COL':<10} {'KIND':<16} {'LEXEME':<16} VALUE")
    for token in tokens:
        position = f"{token.line}:{token.column}"
        print(f"{position:<10} {token.kind:<16} {token.lexeme!r:<16} {token.value!r}")


def _show_vm_step(pc, instruction, stack):
    operation = disassemble([instruction])[5:]
    print(f"{pc:04d} {operation:<24} {list(stack)!r}")


def main(arguments: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if arguments is None else arguments
    parser = argparse.ArgumentParser(prog="python -m nitlang")
    parser.add_argument(
        "source",
        metavar="FILE.nit",
        type=Path,
    )
    backend = parser.add_mutually_exclusive_group()
    backend.add_argument(
        "--tokens",
        "--lexer",
        action="store_true",
        help="show lexer tokens and stop",
    )
    backend.add_argument(
        "--ast",
        "--parser",
        action="store_true",
        help="show the surface AST and stop",
    )
    backend.add_argument(
        "--core-ast",
        "--desugar",
        action="store_true",
        help="show the desugared AST and stop",
    )
    backend.add_argument(
        "--check",
        "--checker",
        action="store_true",
        help="show static type-check results and stop",
    )
    backend.add_argument(
        "--vm",
        action="store_true",
        help="execute the supported subset on the bytecode VM",
    )
    backend.add_argument(
        "--bytecode",
        action="store_true",
        help="show compiled bytecode without executing it",
    )
    backend.add_argument(
        "--vm-trace",
        action="store_true",
        help="show executed VM instructions and stack states",
    )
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
        # Inspection modes stop at their requested stage.
        if options.tokens:
            _show_tokens(tokens)
            return 0
        surface = Parser(tokens).parse()
        if options.ast:
            pprint(surface, width=100)
            return 0
        program = Desugarer().desugar(surface)
        if options.core_ast:
            pprint(program, width=100)
            return 0
        checker = TypeChecker()
        checker.check(program)
        if options.check:
            print("Type check: OK")
            print("Global bindings:")
            for name, cell in checker.global_scope.values.items():
                print(f"  {name}: {checker._show(cell.value)}")
            for name in checker.classes:
                print(f"  {name}: class")
            return 0

        if options.vm or options.bytecode or options.vm_trace:
            instructions = Compiler().compile(program)
            if options.bytecode:
                print(disassemble(instructions))

            elif options.vm_trace:
                print(f"{'PC':<4} {'INSTRUCTION':<24} STACK BEFORE")
                VirtualMachine(output=lambda value: None, trace=_show_vm_step).run(instructions)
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
