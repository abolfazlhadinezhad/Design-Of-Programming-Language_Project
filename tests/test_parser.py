import unittest

from nitlang.errors import SyntaxError
from nitlang.lexer import Lexer
from nitlang.nodes import Binary, If, Let, Print, While
from nitlang.parser import Parser


def parse(source):
    return Parser(Lexer(source).scan_tokens()).parse()


class ParserTests(unittest.TestCase):
    def test_operator_precedence_and_parentheses_shape_the_ast(self):
        statement = parse("print((10 + 20) * 3)")[0]
        expression = statement.value
        self.assertEqual(expression.operator, "*")
        self.assertIsInstance(expression.left, Binary)
        self.assertEqual(expression.left.operator, "+")
        self.assertEqual(expression.right.value, 3)

    def test_parses_typed_and_inferred_let_and_assignment(self):
        statements = parse("let age:int = 20\nlet active = true\nage = age + 1")
        self.assertIsInstance(statements[0], Let)
        self.assertEqual(statements[0].annotation, "int")
        self.assertIsNone(statements[1].annotation)
        self.assertEqual(statements[2].name, "age")

    def test_parses_if_else_and_while_blocks(self):
        statements = parse(
            'let x = 0\nif x > 0 then {\n print("large")\n} else {\n print("small")\n}'
            "\nwhile x < 2 do {\n x = x + 1\n}"
        )
        self.assertIsInstance(statements[1], If)
        self.assertEqual(len(statements[1].then_block.statements), 1)
        self.assertIsInstance(statements[1].else_block.statements[0], Print)
        self.assertIsInstance(statements[2], While)

    def test_reports_missing_delimiters_as_syntax_errors(self):
        with self.assertRaises(SyntaxError):
            parse("let x = (1 + 2")
        with self.assertRaises(SyntaxError):
            parse("if true { print(1) }")


if __name__ == "__main__":
    unittest.main()
