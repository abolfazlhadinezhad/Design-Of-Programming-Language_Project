import unittest

from nitlang.checker import TypeChecker
from nitlang.errors import TypeError
from nitlang.lexer import Lexer
from nitlang.parser import Parser


def check(source):
    TypeChecker().check(Parser(Lexer(source).scan_tokens()).parse())


class TypeCheckerTests(unittest.TestCase):
    def test_accepts_annotated_inferred_and_all_primitive_types(self):
        check('let count:int = 1\nlet ready:bool = true\nlet name:string = "Ali"\nlet next = count + 1')

    def test_rejects_initial_value_that_disagrees_with_annotation(self):
        with self.assertRaises(TypeError):
            check('let x:int = "hello"')

    def test_rejects_assignment_with_wrong_type(self):
        with self.assertRaises(TypeError):
            check('let x = 1\nx = false')

    def test_checks_arithmetic_and_comparison_operand_types(self):
        for source in ['print("hello" - 10)', 'print(true * 2)', 'print("a" < "b")']:
            with self.subTest(source=source), self.assertRaises(TypeError):
                check(source)

    def test_checks_boolean_conditions(self):
        for source in ['if 1 then { print(1) }', 'while "yes" do { print(1) }']:
            with self.subTest(source=source), self.assertRaises(TypeError):
                check(source)

    def test_checks_undefined_reads_and_assignment_targets(self):
        for source in ['print(missing)', 'missing = 2']:
            with self.subTest(source=source), self.assertRaises(TypeError):
                check(source)

    def test_shadowing_is_local_and_assignment_updates_the_outer_binding(self):
        check('let x = 1\n{\n let x = "inner"\n print(x)\n x = "updated"\n}\nprint(x)')

    def test_block_local_names_do_not_escape_their_scope(self):
        with self.assertRaises(TypeError):
            check('{ let inside = 1 }\nprint(inside)')

    def test_distinguishes_bool_from_int(self):
        with self.assertRaises(TypeError):
            check('let x:int = true')

    def test_rejects_duplicate_name_in_the_same_scope(self):
        with self.assertRaises(TypeError):
            check('let x = 1\nlet x = 2')


if __name__ == "__main__":
    unittest.main()
