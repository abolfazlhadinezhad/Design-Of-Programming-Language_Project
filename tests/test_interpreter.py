import unittest

from nitlang.checker import TypeChecker
from nitlang.errors import RuntimeError, TypeError
from nitlang.interpreter import Interpreter
from nitlang.lexer import Lexer
from nitlang.parser import Parser


def execute(source):
    program = Parser(Lexer(source).scan_tokens()).parse()
    TypeChecker().check(program)
    output = []
    Interpreter(output.append).run(program)
    return output


class InterpreterTests(unittest.TestCase):
    def test_arithmetic_precedence_and_parentheses(self):
        self.assertEqual(execute("print(10 + 20 * 3)\nprint((10 + 20) * 3)"), ["70", "90"])

    def test_values_and_comparisons(self):
        self.assertEqual(
            execute(
                'print(1 < 2)\nprint(2 > 1)\nprint(4 <= 4)\nprint(4 >= 4)\n'
                'print(4 != 5)\nprint(false == true)\nprint("a" == "a")\nprint("NITLang")'
            ),
            ["true", "true", "true", "true", "true", "false", "true", "NITLang"],
        )

    def test_assignment_and_lexical_shadowing(self):
        self.assertEqual(
            execute('let x = 1\n{\n let x = "inner"\n print(x)\n}\nx = x + 2\nprint(x)'),
            ["inner", "3"],
        )

    def test_if_and_else_choose_one_block(self):
        source = 'let x = 3\nif x > 2 then { print("large") } else { print("small") }'
        self.assertEqual(execute(source), ["large"])
        self.assertEqual(execute('if false then { print(1) } else { print(2) }'), ["2"])

    def test_while_loop_updates_outer_variable(self):
        self.assertEqual(execute("let x = 0\nwhile x < 3 do {\n x = x + 1\n}\nprint(x)"), ["3"])

    def test_integer_division_truncates_toward_zero(self):
        self.assertEqual(
            execute("print(7 / 2)\nprint((0 - 7) / 2)\nprint(0 - 1)\nprint(999999999999999999999)"),
            ["3", "-3", "-1", "999999999999999999999"],
        )

    def test_division_by_zero_is_a_controlled_runtime_error(self):
        with self.assertRaises(RuntimeError) as caught:
            execute("print(10 / 0)")
        self.assertEqual(caught.exception.kind, "Runtime Error")
        self.assertEqual((caught.exception.line, caught.exception.column), (1, 10))

    def test_bad_program_fails_the_static_check(self):
        program = Parser(Lexer('print("before")\nlet x:int = "hello"').scan_tokens()).parse()
        with self.assertRaises(TypeError):
            TypeChecker().check(program)


if __name__ == "__main__":
    unittest.main()
