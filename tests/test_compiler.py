import unittest

from nitlang.bytecode import OpCode
from nitlang.compiler import Compiler
from nitlang.errors import UnsupportedFeature
from tests.support import prepare


def compile_source(source):
    return Compiler().compile(prepare(source))


class CompilerTests(unittest.TestCase):
    def test_compiles_precedence_in_postfix_execution_order(self):
        code = compile_source('print(2 + 3 * 4)')
        self.assertEqual([item.opcode for item in code],
                         [OpCode.PUSH_CONST, OpCode.PUSH_CONST, OpCode.PUSH_CONST,
                          OpCode.MUL, OpCode.ADD, OpCode.PRINT, OpCode.HALT])
        self.assertEqual([item.operand for item in code[:3]], [2, 3, 4])

    def test_definitions_assignments_and_scopes_have_distinct_instructions(self):
        code = compile_source('let x = 1\n{ let x = 2\nx = 3\nprint(x) }\nprint(x)')
        self.assertEqual([item.opcode for item in code].count(OpCode.DEFINE), 2)
        self.assertEqual([item.opcode for item in code].count(OpCode.STORE), 1)
        self.assertEqual([item.opcode for item in code].count(OpCode.ENTER_SCOPE), 1)
        self.assertEqual([item.opcode for item in code].count(OpCode.EXIT_SCOPE), 1)

    def test_source_positions_survive_compilation(self):
        divide = next(item for item in compile_source('print(10 / 0)') if item.opcode == OpCode.DIV)
        self.assertEqual((divide.line, divide.column), (1, 10))

    def test_empty_program_and_compiler_reuse(self):
        compiler = Compiler()
        first = compiler.compile(prepare('print(1)'))
        self.assertEqual([item.opcode for item in compiler.compile([])], [OpCode.HALT])
        self.assertEqual(len(first), 3)

    def test_unsupported_features_are_rejected_by_the_compiler(self):
        sources = ['func f() = {}', 'let f = lambda (x:int) -> x', 'let xs = [1]',
                   'let a = 1\nlet r = ref a', 'class A {}', 'throw "x"',
                   'try {} catch e {}']
        for source in sources:
            with self.subTest(source=source), self.assertRaisesRegex(UnsupportedFeature, 'VM backend'):
                compile_source(source)
