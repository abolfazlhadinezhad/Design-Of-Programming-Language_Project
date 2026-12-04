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

    def test_deeply_nested_empty_lists_remain_homogeneous(self):
        self.assertEqual(execute('print([[[]], [[1]]])\nprint([[[1]], [[]]])'),
                         ['[[[]], [[1]]]', '[[[1]], [[]]]'])

    def test_lists_of_booleans_strings_and_functions(self):
        self.assertEqual(execute(
            'print(map(lambda (x:int) -> x > 1, [1, 2]))\n'
            'print(map(lambda (x:string) -> x, ["a", "b"]))\n'
            'let functions = [lambda (x:int) -> x + 1, lambda (x:int) -> x * 2]\n'
            'print(map(lambda (f:fn(int)->int) -> f(3), functions))'
        ), ['[false, true]', '[a, b]', '[4, 6]'])

    def test_map_returns_new_list_and_leaves_input_unchanged(self):
        self.assertEqual(execute(
            'let values = [1, 2]\nlet doubled = map(lambda (x:int) -> x * 2, values)\n'
            'print(values)\nprint(doubled)'
        ), ['[1, 2]', '[2, 4]'])

    def test_map_builds_independent_function_closures(self):
        self.assertEqual(execute(
            'func makeAdder(x:int) = { return lambda (y:int) -> x + y }\n'
            'let adders = map(makeAdder, [1, 10])\n'
            'print(map(lambda (f:fn(int)->int) -> f(3), adders))'
        ), ['[4, 13]'])

    def test_nested_maps_and_typed_empty_list(self):
        self.assertEqual(execute(
            'let empty:list[int] = []\n'
            'print(map(lambda (x:int) -> x * 2, empty))\n'
            'print(map(lambda (row:list[int]) -> map(lambda (x:int) -> x + 1, row), '
            '[[], [1, 2]]))'
        ), ['[]', '[[], [2, 3]]'])


if __name__ == "__main__":
    unittest.main()
