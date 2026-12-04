"""Small source-to-execution helpers for Phase 03 integration tests."""

from nitlang.checker import TypeChecker
from nitlang.interpreter import Interpreter
from nitlang.lexer import Lexer
from nitlang.parser import Parser


def prepare(source):
    program = Parser(Lexer(source).scan_tokens()).parse()
    TypeChecker().check(program)
    return program


def execute(source):
    program = prepare(source)
    output = []
    Interpreter(output.append).run(program)
    return output
