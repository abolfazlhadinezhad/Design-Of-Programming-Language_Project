import unittest

from nitlang.checker import TypeChecker
from nitlang.errors import RuntimeError
from nitlang.interpreter import Interpreter
from nitlang.lexer import Lexer
from nitlang.parser import Parser


def execute(source):
    program = Parser(Lexer(source).scan_tokens()).parse()
    TypeChecker().check(program)
    output = []
    Interpreter(output.append).run(program)
    return output


class FunctionRuntimeTests(unittest.TestCase):
    def test_function_values_returns_and_void_calls(self):
        self.assertEqual(
            execute(
                'func add(a:int, b:int):int = { return a + b }\n'
                'func announce() = { print("ready") }\n'
                'print(add(10, 20))\nannounce()'
            ),
            ["30", "ready"],
        )

    def test_nested_calls_and_return_from_nested_blocks(self):
        self.assertEqual(
            execute(
                "func inc(n:int):int = { return n + 1 }\n"
                "func nested():int = { if true then { { return inc(8) } } else { return 0 } }\n"
                "print(inc(nested()))"
            ),
            ["10"],
        )

    def test_factorial_recursion_and_zero_boundary(self):
        self.assertEqual(
            execute(
                "func fact(n:int):int = {\n"
                " if n == 0 then { return 1 } else { return n * fact(n - 1) }\n"
                "}\nprint(fact(5))\nprint(fact(0))"
            ),
            ["120", "1"],
        )

    def test_each_call_has_an_independent_parameter_environment(self):
        self.assertEqual(
            execute(
                "func increment(n:int):int = { n = n + 1\n return n }\n"
                "let original = 4\nprint(increment(original))\nprint(increment(original))\nprint(original)"
            ),
            ["5", "5", "4"],
        )

    def test_arguments_are_evaluated_eagerly_from_left_to_right(self):
        self.assertEqual(
            execute(
                "func mark(text:string):int = { print(text)\n return 1 }\n"
                "func pair(a:int, b:int):int = { return a + b }\n"
                'print(pair(mark("first"), mark("second")))'
            ),
            ["first", "second", "2"],
        )

    def test_scope_is_lexical_not_dynamic(self):
        self.assertEqual(
            execute(
                "let value = 10\n"
                "func read():int = { return value }\n"
                "func caller():int = { let value = 20\n return read() }\n"
                "print(caller())"
            ),
            ["10"],
        )

    def test_lambda_is_a_first_class_value_and_can_be_passed(self):
        self.assertEqual(
            execute(
                "func apply(f:fn(int)->int, value:int):int = { return f(value) }\n"
                "let double = lambda (x:int) -> x * 2\n"
                "print(double(5))\nprint(apply(double, 4))"
            ),
            ["10", "8"],
        )

    def test_closure_returned_from_function_keeps_its_lexical_environment(self):
        self.assertEqual(
            execute(
                "func makeAdder(x:int) = { return lambda (y:int) -> x + y }\n"
                "let addFive = makeAdder(5)\nprint(addFive(3))"
            ),
            ["8"],
        )

    def test_closures_from_separate_calls_keep_independent_captured_values(self):
        self.assertEqual(
            execute(
                "func makeAdder(x:int) = { return lambda (y:int) -> x + y }\n"
                "let addTwo = makeAdder(2)\nlet addTen = makeAdder(10)\n"
                "print(addTwo(3))\nprint(addTen(3))\nprint(addTwo(4))"
            ),
            ["5", "13", "6"],
        )

    def test_eager_argument_division_error_occurs_even_when_parameter_is_unused(self):
        with self.assertRaises(RuntimeError):
            execute("func ignore(value:int):int = { return 1 }\nprint(ignore(1 / 0))")


if __name__ == "__main__":
    unittest.main()
