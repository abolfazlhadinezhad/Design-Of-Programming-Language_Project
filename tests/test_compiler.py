import unittest

from nitlang.bytecode import OpCode
from nitlang.compiler import Compiler
from nitlang.errors import UnsupportedFeature
from nitlang.lexer import Lexer
from nitlang.parser import Parser
from tests.support import prepare


def compile_source(source):
    return Compiler().compile(prepare(source))


class CompilerTests(unittest.TestCase):
    def test_if_else_targets_are_resolved_to_else_body_and_halt(self):
        code = compile_source('if true then { print(1) } else { print(2) }')
        false_jump = next(item for item in code if item.opcode == OpCode.JUMP_IF_FALSE)
        end_jump = next(item for item in code if item.opcode == OpCode.JUMP)
        self.assertEqual(code[false_jump.operand].opcode, OpCode.ENTER_SCOPE)
        self.assertEqual(code[end_jump.operand].opcode, OpCode.HALT)

    def test_while_contains_a_back_jump_and_exit_target(self):
        code = compile_source('let x = 0\nwhile x < 3 do { x = x + 1 }')
        back_jump = next(item for item in code if item.opcode == OpCode.JUMP)
        exit_jump = next(item for item in code if item.opcode == OpCode.JUMP_IF_FALSE)
        self.assertEqual(code[back_jump.operand].opcode, OpCode.LOAD)
        self.assertEqual(code[exit_jump.operand].opcode, OpCode.HALT)

    def test_desugared_for_and_and_have_only_resolved_core_instructions(self):
        code = compile_source('for i in range(0, 3) { if i > 0 and true then { print(i) } }')
        jumps = [item for item in code if item.opcode in {OpCode.JUMP, OpCode.JUMP_IF_FALSE}]
        self.assertGreaterEqual(len(jumps), 4)
        self.assertTrue(all(type(item.operand) is int and 0 <= item.operand < len(code) for item in jumps))
        self.assertEqual(code[-1].opcode, OpCode.HALT)

    def test_unsupported_nodes_in_unreachable_branches_are_still_rejected(self):
        for source in ['print(1)\nif false then { func f() = {} }',
                       'while false do { let xs = [] }']:
            with self.subTest(source=source), self.assertRaises(UnsupportedFeature):
                compile_source(source)

    def test_compiler_requires_sugars_to_be_lowered(self):
        for source in ['for i in range(0, 1) {}', 'print(false and true)']:
            surface = Parser(Lexer(source).scan_tokens()).parse()
            with self.subTest(source=source), self.assertRaises(UnsupportedFeature):
                Compiler().compile(surface)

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
