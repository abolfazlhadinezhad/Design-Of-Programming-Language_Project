import unittest

from nitlang.checker import TypeChecker
from nitlang.errors import TypeError
from nitlang.lexer import Lexer
from nitlang.parser import Parser


def check(source):
    TypeChecker().check(Parser(Lexer(source).scan_tokens()).parse())


class FunctionTypeCheckerTests(unittest.TestCase):
    def test_checks_annotated_function_and_nested_calls(self):
        check(
            "func inc(x:int):int = { return x + 1 }\n"
            "func twice(x:int):int = { return inc(inc(x)) }\n"
            "print(twice(3))"
        )

    def test_accepts_void_functions_and_call_statements(self):
        check('func announce() = { print("ready") }\nannounce()')

    def test_checks_recursion_with_explicit_return_type(self):
        check(
            "func fact(n:int):int = {\n"
            " if n == 0 then { return 1 } else { return n * fact(n - 1) }\n"
            "}\nprint(fact(5))"
        )

    def test_rejects_wrong_argument_count_and_type(self):
        cases = [
            "func add(a:int, b:int):int = { return a + b }\nadd(1)",
            'func add(a:int, b:int):int = { return a + b }\nadd(1, "two")',
        ]
        for source in cases:
            with self.subTest(source=source), self.assertRaises(TypeError):
                check(source)

    def test_rejects_wrong_or_missing_return_values(self):
        cases = [
            "func wrong():int = { return true }",
            "func missing():int = { print(1) }",
            "return 1",
        ]
        for source in cases:
            with self.subTest(source=source), self.assertRaises(TypeError):
                check(source)

    def test_checks_inferred_function_return_and_closure_type(self):
        check(
            "func makeAdder(x:int) = { return lambda (y:int) -> x + y }\n"
            "let addFive = makeAdder(5)\nprint(addFive(3))"
        )

    def test_function_values_can_be_passed_to_typed_parameters(self):
        check(
            "func apply(f:fn(int)->int, x:int):int = { return f(x) }\n"
            "let double = lambda (n:int) -> n * 2\nprint(apply(double, 5))"
        )

    def test_checks_homogeneous_and_annotated_lists(self):
        check("let values:list[int] = [1, 2, 3]\nlet empty:list[string] = []")
        with self.assertRaises(TypeError):
            check('let invalid = [1, "two"]')

    def test_checks_map_callback_and_empty_list(self):
        check("let values = map(lambda (n:int) -> n * 2, [1, 2])\nlet empty = map(lambda (n:int) -> n + 1, [])")
        with self.assertRaises(TypeError):
            check('map(lambda (n:int) -> n, ["wrong"])')

    def test_recursive_function_requires_return_annotation(self):
        with self.assertRaises(TypeError):
            check("func count(n:int) = { if n == 0 then { return 0 } else { return count(n - 1) } }")


if __name__ == "__main__":
    unittest.main()
