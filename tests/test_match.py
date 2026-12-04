from dataclasses import fields, is_dataclass
import unittest

from nitlang.compiler import Compiler
from nitlang.desugar import Desugarer
from nitlang.errors import RuntimeError, TypeError, UnsupportedFeature
from nitlang.interpreter import Interpreter
from nitlang.lexer import Lexer
from nitlang.nodes import And, Match
from nitlang.parser import Parser
from tests.support import execute, prepare


class MatchTests(unittest.TestCase):
    def test_requested_match_example(self):
        self.assertEqual(execute('let x = 2\nlet result = match x {\n'
                                 '1 -> "one"\n2 -> "two"\n_ -> "other"\n}\nprint(result)'), ['two'])

    def test_boolean_string_and_wildcard_patterns(self):
        cases = [('true', 'true', 'yes'), ('false', 'true', 'no'),
                 ('"hi"', '"hi"', 'yes'), ('"other"', '"hi"', 'no'), ('""', '""', 'yes')]
        for subject, pattern, expected in cases:
            with self.subTest(subject=subject, pattern=pattern):
                self.assertEqual(execute(f'print(match {subject} {{ {pattern} -> "yes"\n_ -> "no" }})'), [expected])

    def test_signed_integer_patterns_zero_and_large_values(self):
        self.assertEqual(execute('print(match (0 - 12) { -12 -> "negative"\n_ -> "other" })\n'
                                 'print(match 0 { 0 -> "zero"\n_ -> "other" })\n'
                                 'print(match 99999999999999999999 { 99999999999999999999 -> 7\n_ -> 0 })'),
                         ['negative', 'zero', '7'])

    def test_first_matching_arm_wins_and_duplicate_literals_are_allowed(self):
        self.assertEqual(execute('print(match 2 { 2 -> 10\n2 -> 1 / 0\n_ -> 20 })'), ['10'])

    def test_subject_is_evaluated_exactly_once(self):
        self.assertEqual(execute('let calls = 0\nfunc next():int = { calls = calls + 1\nreturn 2 }\n'
                                 'print(match next() { 1 -> "one"\n2 -> "two"\n_ -> "other" })\nprint(calls)'),
                         ['two', '1'])

    def test_only_selected_branch_is_evaluated(self):
        self.assertEqual(execute('func mark(n:int):int = { print(n)\nreturn n }\n'
                                 'print(match 2 { 1 -> mark(1)\n2 -> mark(2)\n_ -> 10 / 0 })'), ['2', '2'])

    def test_selected_branch_runtime_error_is_not_suppressed(self):
        with self.assertRaisesRegex(RuntimeError, 'division by zero'):
            execute('print(match 1 { 1 -> 10 / 0\n_ -> 0 })')

    def test_match_results_in_arithmetic_assignment_and_function_arguments(self):
        self.assertEqual(execute('func double(n:int):int = { return n * 2 }\nlet result = 0\n'
                                 'result = 3 + (match 2 { 2 -> 4\n_ -> 0 })\n'
                                 'print(double(match result { 7 -> 5\n_ -> 1 }))'), ['10'])

    def test_wildcard_does_not_bind_or_shadow_underscore(self):
        self.assertEqual(execute('let _ = 8\nprint(match 5 { _ -> _ + 1 })\nprint(_)'), ['9', '8'])

    def test_match_result_can_be_a_function_value(self):
        self.assertEqual(execute('let f = match true { true -> lambda (n:int) -> n + 1\n'
                                 '_ -> lambda (n:int) -> n * 2 }\nprint(f(3))'), ['4'])

    def test_match_list_result_uses_existing_structural_type_join(self):
        self.assertEqual(execute('let values:list[int] = match false { true -> []\n_ -> [2, 3] }\n'
                                 'print(map(lambda (n:int) -> n * 2, values))'), ['[4, 6]'])

    def test_desugaring_visits_subject_and_every_branch_but_keeps_match_core_node(self):
        surface = Parser(Lexer('print(match (true and true) { true -> false and true\n_ -> true })').scan_tokens()).parse()
        core = Desugarer().desugar(surface)
        self.assertIsInstance(core[0].value, Match)
        self.assertIsInstance(surface[0].value.subject, And)

        def walk(node):
            if isinstance(node, list):
                for item in node:
                    yield from walk(item)
            elif is_dataclass(node):
                yield node
                for field in fields(node):
                    yield from walk(getattr(node, field.name))

        self.assertFalse(any(isinstance(node, And) for node in walk(core)))
        self.assertEqual(execute('print(match (true and true) { true -> false and true\n_ -> true })'), ['false'])

    def test_pattern_and_subject_types_must_match_exactly(self):
        cases = ['match true { 1 -> 1\n_ -> 0 }', 'match 1 { true -> 1\n_ -> 0 }',
                 'match 1 { "1" -> 1\n_ -> 0 }', 'match "x" { false -> 1\n_ -> 0 }']
        for expression in cases:
            with self.subTest(expression=expression), self.assertRaises(TypeError):
                prepare('print(' + expression + ')')

    def test_subject_is_restricted_to_primitive_values(self):
        cases = ['print(match [] { _ -> 1 })', 'let f = lambda () -> 1\nprint(match f { _ -> 1 })',
                 'let a = 1\nprint(match ref a { _ -> 1 })',
                 'class A {}\nprint(match new A() { _ -> 1 })',
                 'func f() = {}\nprint(match f() { _ -> 1 })']
        for source in cases:
            with self.subTest(source=source), self.assertRaises(TypeError):
                prepare(source)

    def test_exactly_one_final_wildcard_is_required(self):
        for expression in ['match 1 {}', 'match 1 { 1 -> 2 }',
                           'match 1 { _ -> 1\n1 -> 2 }', 'match 1 { _ -> 1\n_ -> 2 }']:
            with self.subTest(expression=expression), self.assertRaisesRegex(TypeError, 'wildcard'):
                prepare('print(' + expression + ')')

    def test_all_branch_results_are_checked_even_when_not_selected(self):
        cases = ['print(match 1 { 1 -> 2\n_ -> "bad" })',
                 'print(match 1 { 1 -> 2\n1 -> true\n_ -> 3 })',
                 'print(match 1 { 1 -> 2\n_ -> missing })',
                 'func f() = {}\nprint(match 1 { 1 -> 2\n_ -> f() })',
                 'print(match true { true -> [1]\n_ -> [false] })']
        for source in cases:
            with self.subTest(source=source), self.assertRaises(TypeError):
                prepare(source)

    def test_vm_rejects_match_instead_of_lowering_it_or_falling_back(self):
        with self.assertRaisesRegex(UnsupportedFeature, 'match expressions'):
            Compiler().compile(prepare('print(match 1 { _ -> 2 })'))

    def test_runtime_matching_distinguishes_bool_and_int_if_checker_is_bypassed(self):
        program = Parser(Lexer('print(match true { 1 -> "wrong"\n_ -> "right" })').scan_tokens()).parse()
        output = []
        Interpreter(output.append).run(Desugarer().desugar(program))
        self.assertEqual(output, ['right'])

    def test_nonexhaustive_match_is_controlled_if_checker_is_bypassed(self):
        program = Parser(Lexer('print(match 2 { 1 -> 0 })').scan_tokens()).parse()
        with self.assertRaisesRegex(RuntimeError, 'non-exhaustive match'):
            Interpreter().run(Desugarer().desugar(program))
