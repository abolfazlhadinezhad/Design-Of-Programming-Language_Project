import unittest

from nitlang.errors import SyntaxError
from nitlang.lexer import Lexer
from nitlang.nodes import Binary, Literal, Match
from nitlang.parser import Parser


def parse(source):
    return Parser(Lexer(source).scan_tokens()).parse()


class MatchParserTests(unittest.TestCase):
    def test_lexer_recognizes_match_without_reserving_underscore_variables(self):
        tokens = Lexer('match value { _ -> "fallback" }\nlet _ = 1').scan_tokens()
        self.assertEqual(tokens[0].kind, 'MATCH')
        self.assertEqual((tokens[3].kind, tokens[3].lexeme), ('IDENTIFIER', '_'))
        self.assertEqual(tokens[4].kind, 'ARROW')

    def test_match_is_an_expression_with_positioned_literal_arms(self):
        expression = parse('let result = match x {\n1 -> "one"\n2 -> "two"\n_ -> "other"\n}')[0].initializer
        self.assertIsInstance(expression, Match)
        self.assertEqual(expression.subject.name, 'x')
        self.assertEqual(expression.arms[1].pattern, Literal(2, 3, 1))
        self.assertIsNone(expression.arms[-1].pattern)

    def test_bool_string_and_signed_integer_patterns(self):
        cases = [('true', True), ('"hello"', 'hello'), ('-12', -12)]
        for pattern, expected in cases:
            with self.subTest(pattern=pattern):
                arm = parse(f'print(match x {{ {pattern} -> 1\n_ -> 0 }})')[0].value.arms[0]
                self.assertEqual(arm.pattern.value, expected)
                self.assertIs(type(arm.pattern.value), type(expected))

    def test_match_result_participates_in_larger_expression(self):
        expression = parse('print((match x { _ -> 3 }) + 1)')[0].value
        self.assertIsInstance(expression, Binary)
        self.assertIsInstance(expression.left, Match)

    def test_multiline_branch_body_and_nested_match_expression(self):
        expression = parse('let x = match 1\n{\n1 ->\nmatch true { _ -> 3 }\n_ -> 0\n}')[0].initializer
        self.assertIsInstance(expression.arms[0].body, Match)

    def test_only_literal_and_wildcard_patterns_are_accepted(self):
        for pattern in ['name', '[1]', '(1)', '1 + 1', 'true and false', '-name']:
            with self.subTest(pattern=pattern), self.assertRaises(SyntaxError):
                parse(f'print(match 1 {{ {pattern} -> 2\n_ -> 0 }})')

    def test_missing_arrow_brace_or_arm_separator_is_a_syntax_error(self):
        for source in ['print(match 1 { 1 "one"\n_ -> "other" })',
                       'let x = match 1 { _ -> 2', 'let x = match 1 { 1 -> 2 _ -> 3 }']:
            with self.subTest(source=source), self.assertRaises(SyntaxError):
                parse(source)
