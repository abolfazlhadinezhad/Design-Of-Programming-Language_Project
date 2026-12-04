from dataclasses import fields, is_dataclass
import unittest

from nitlang.checker import TypeChecker
from nitlang.desugar import Desugarer
from nitlang.errors import RuntimeError, SyntaxError, TypeError
from nitlang.interpreter import Interpreter
from nitlang.lexer import Lexer
from nitlang.nodes import Assign, Block, For, Let, While
from nitlang.parser import Parser
from tests.support import execute, prepare


def parse(source):
    return Parser(Lexer(source).scan_tokens()).parse()


def walk(value):
    if isinstance(value, list):
        for item in value:
            yield from walk(item)
    elif is_dataclass(value):
        yield value
        for field in fields(value):
            yield from walk(getattr(value, field.name))


class ForDesugaringTests(unittest.TestCase):
    def test_pdf_for_loop_and_empty_ranges(self):
        self.assertEqual(execute('for i in range(0, 5) { print(i) }'), ['0', '1', '2', '3', '4'])
        self.assertEqual(execute('for i in range(2, 2) { print(i) }\n'
                                 'for j in range(5, 0) { print(j) }'), [])

    def test_bounds_evaluated_once_in_order_even_for_empty_range(self):
        self.assertEqual(execute(
            'func bound(label:string, n:int):int = { print(label)\nreturn n }\n'
            'for i in range(bound("start", 0), bound("end", 2)) { print(i) }\n'
            'for j in range(bound("empty start", 2), bound("empty end", 1)) { print(j) }'
        ), ['start', 'end', '0', '1', 'empty start', 'empty end'])

    def test_end_bound_is_not_recomputed_after_mutation(self):
        self.assertEqual(execute(
            'let end = 3\nfor i in range(0, end) { print(i)\nend = 0 }'
        ), ['0', '1', '2'])

    def test_nested_for_with_same_iterator_name_shadows_lexically(self):
        self.assertEqual(execute(
            'for i in range(0, 2) { print(i)\n'
            'for i in range(5, 7) { print(i) }\nprint(i) }'
        ), ['0', '5', '6', '0', '1', '5', '6', '1'])

    def test_iterator_scope_and_bounds_see_outer_binding(self):
        self.assertEqual(execute(
            'let i = 2\nfor i in range(i, i + 2) { print(i) }\nprint(i)'
        ), ['2', '3', '2'])
        with self.assertRaises(TypeError):
            prepare('for i in range(0, 1) {}\nprint(i)')

    def test_user_names_and_body_shadowing_do_not_affect_counter(self):
        self.assertEqual(execute(
            'let _for_index_0 = 99\nlet _for_end_1 = 88\n'
            'for i in range(0, 2) { i = 100\n{ let i = "inner"\nprint(i) } }\n'
            'print(_for_index_0)\nprint(_for_end_1)'
        ), ['inner', 'inner', '99', '88'])

    def test_each_iteration_has_its_own_captured_cell(self):
        self.assertEqual(execute(
            'let first:fn()->int = lambda () -> 99\nlet last:fn()->int = lambda () -> 99\n'
            'for i in range(0, 2) {\nif i == 0 then { first = lambda () -> i }\n'
            'else { last = lambda () -> i }\n}\nprint(first())\nprint(last())'
        ), ['0', '1'])

    def test_reference_to_iterator_retains_that_iterations_cell(self):
        self.assertEqual(execute(
            'let x = 99\nlet saved = ref x\nlet read:fn()->int = lambda () -> 99\n'
            'for i in range(0, 2) { if i == 0 then { saved = ref i\nread = lambda () -> i } }\n'
            'saved := 20\nprint(read())\nprint(x)'
        ), ['20', '99'])

    def test_returns_in_lowered_function_and_if_bodies(self):
        self.assertEqual(execute(
            'func first():int = { if true then { for i in range(3, 5) { return i } }\n'
            'return 0 }\nprint(first())'
        ), ['3'])

    def test_non_integer_bounds_and_bad_body_are_checked_before_execution(self):
        for source in ['for i in range(true, 2) {}', 'for i in range(0, "x") {}',
                       'for i in range(0, 0) { let wrong:int = false }']:
            with self.subTest(source=source), self.assertRaises(TypeError):
                prepare(source)

    def test_only_two_bound_range_syntax_is_accepted(self):
        for source in ['for i in range(5) {}', 'for i in range(0, 5, 2) {}',
                       'for i in [1, 2] {}', 'for i range(0, 1) {}']:
            with self.subTest(source=source), self.assertRaises(SyntaxError):
                parse(source)

    def test_surface_for_becomes_only_core_nodes_without_mutating_input(self):
        surface = parse('for i in range(0, 2) { for j in range(1, 3) { print(i + j) } }')
        self.assertIsInstance(surface[0], For)
        core = Desugarer().desugar(surface)
        self.assertIsInstance(core[0], Block)
        self.assertTrue(all(isinstance(node, Let) for node in core[0].statements[:2]))
        loop = core[0].statements[2]
        self.assertIsInstance(loop, While)
        self.assertIsInstance(loop.body.statements[-1], Assign)
        self.assertFalse(any(isinstance(node, For) for node in walk(core)))
        hidden_names = [node.name for node in walk(core) if isinstance(node, Let) and node.name.startswith('$')]
        self.assertEqual(len(hidden_names), len(set(hidden_names)))
        self.assertIsInstance(surface[0], For)
        self.assertEqual(Desugarer().desugar(core), core)
        TypeChecker().check(core)

    def test_core_consumers_reject_surface_for_instead_of_executing_it(self):
        surface = parse('for i in range(0, 1) {}')
        with self.assertRaisesRegex(TypeError, 'Core AST'):
            TypeChecker().check(surface)
        with self.assertRaisesRegex(RuntimeError, 'Core AST'):
            Interpreter().run(surface)
