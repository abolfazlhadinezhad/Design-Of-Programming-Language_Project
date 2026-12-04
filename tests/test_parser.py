import unittest

from nitlang.errors import SyntaxError
from nitlang.lexer import Lexer
from nitlang.nodes import Binary, Call, ExpressionStatement, FunctionDeclaration, If, Lambda, Let, ListLiteral, Print, Return, While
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
        self.assertEqual(statements[0].annotation.name, "int")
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

    def test_parses_function_declaration_return_and_call(self):
        statements = parse("func add(a:int, b:int):int = { return a + b }\nprint(add(10, 20))")
        self.assertIsInstance(statements[0], FunctionDeclaration)
        self.assertEqual([param.name for param in statements[0].parameters], ["a", "b"])
        self.assertEqual(statements[0].return_annotation.name, "int")
        self.assertIsInstance(statements[0].body.statements[0], Return)
        self.assertIsInstance(statements[1].value, Call)

    def test_parses_lambda_lists_and_multiline_map_call(self):
        statement = parse("let doubled =\n map(lambda (x:int) -> x * 2,\n [1, 2, 3])")[0]
        call = statement.initializer
        self.assertIsInstance(call, Call)
        self.assertEqual(call.callee.name, "map")
        self.assertIsInstance(call.arguments[0], Lambda)
        self.assertIsInstance(call.arguments[1], ListLiteral)

    def test_parses_inferred_closure_function_body(self):
        function = parse("func makeAdder(x:int) = { return lambda (y:int) -> x + y }")[0]
        self.assertIsNone(function.return_annotation)
        self.assertIsInstance(function.body.statements[0].value, Lambda)

    def test_parses_calls_on_parenthesized_function_values(self):
        for source in ['(lambda (x:int) -> x + 1)(2)', '(build())()', '(f)(1)']:
            with self.subTest(source=source):
                statement = parse(source)[0]
                self.assertIsInstance(statement, ExpressionStatement)
                self.assertIsInstance(statement.expression, Call)

    def test_rejects_non_call_expression_statements(self):
        for source in ['1 + 2', 'f(1) + 2', 'lambda (x:int) -> x', '[1, 2]']:
            with self.subTest(source=source), self.assertRaises(SyntaxError):
                parse(source)


if __name__ == "__main__":
    unittest.main()
