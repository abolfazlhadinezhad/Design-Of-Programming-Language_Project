import unittest

from nitlang.checker import TypeChecker
from nitlang.interpreter import Interpreter
from nitlang.lexer import Lexer
from nitlang.parser import Parser


def execute(source):
    program = Parser(Lexer(source).scan_tokens()).parse()
    TypeChecker().check(program)
    output = []
    Interpreter(output.append).run(program)
    return output


class ListRuntimeTests(unittest.TestCase):
    def test_list_values_print_in_source_order(self):
        self.assertEqual(execute("print([1, 2, 3])\nprint([])"), ["[1, 2, 3]", "[]"])

    def test_map_applies_lambda_to_every_list_item(self):
        self.assertEqual(
            execute("let numbers = [1, 2, 3, 4]\nprint(map(lambda (x:int) -> x * 2, numbers))"),
            ["[2, 4, 6, 8]"],
        )

    def test_map_accepts_named_functions_and_closures(self):
        self.assertEqual(
            execute(
                "func makeAdder(x:int) = { return lambda (y:int) -> x + y }\n"
                "let addFive = makeAdder(5)\nlet values = [1, 2]\n"
                "print(map(addFive, values))"
            ),
            ["[6, 7]"],
        )

    def test_map_on_empty_list_returns_empty_list_without_calling_function(self):
        self.assertEqual(execute("print(map(lambda (x:int) -> 1 / x, []))"), ["[]"])

    def test_map_evaluates_items_in_order(self):
        self.assertEqual(
            execute(
                "func show(x:int):int = { print(x)\n return x * 2 }\n"
                "print(map(show, [3, 1, 2]))"
            ),
            ["3", "1", "2", "[6, 2, 4]"],
        )

    def test_nested_lists_can_be_mapped_and_printed(self):
        self.assertEqual(
            execute("let rows = [[1, 2], [3]]\nprint(map(lambda (row:list[int]) -> row, rows))"),
            ["[[1, 2], [3]]"],
        )


if __name__ == "__main__":
    unittest.main()
