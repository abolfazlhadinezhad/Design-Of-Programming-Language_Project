import unittest

from nitlang.errors import RuntimeError, TypeError
from nitlang.interpreter import Interpreter
from nitlang.lexer import Lexer
from nitlang.parser import Parser
from tests.support import execute, prepare


class ReferenceTests(unittest.TestCase):
    def test_pdf_reference_assignment_and_aliases(self):
        self.assertEqual(execute(
            'let a = 10\nlet b = ref a\nlet c = ref a\nlet alias = b\n'
            'b := 20\nprint(a)\nc := 30\nprint(a)\nalias := 40\nprint(a)'
        ), ['20', '30', '40'])

    def test_normal_values_are_independent_but_references_follow_assignment(self):
        self.assertEqual(execute(
            'let a = 10\nlet copy = a\nlet r = ref a\na = 15\n'
            'r := 20\nprint(a)\nprint(copy)'
        ), ['20', '10'])

    def test_shadowing_does_not_redirect_reference(self):
        self.assertEqual(execute(
            'let a = 10\nlet r = ref a\n{\nlet a = "inner"\nr := 20\n'
            'let local = ref a\nlocal := "changed"\nprint(a)\n}\nprint(a)'
        ), ['changed', '20'])

    def test_reference_outlives_original_scope(self):
        self.assertEqual(execute(
            'func make() = { let x = 1\nreturn ref x }\n'
            'let r = make()\nr := 20\nprint(r)'
        ), ['<reference>'])

    def test_closure_and_returned_reference_share_local_location(self):
        self.assertEqual(execute(
            'let read:fn()->int = lambda () -> 0\n'
            'func make():ref[int] = { let x = 1\nread = lambda () -> x\nreturn ref x }\n'
            'let r = make()\nr := 20\nprint(read())'
        ), ['20'])

    def test_closure_can_mutate_retained_location_after_return(self):
        self.assertEqual(execute(
            'func makeWriter(x:int) = { let r = ref x\n'
            'func write(value:int):int = { r := value\nreturn x }\nreturn write }\n'
            'let first = makeWriter(1)\nlet second = makeWriter(2)\n'
            'print(first(20))\nprint(second(30))\nprint(first(40))'
        ), ['20', '30', '40'])

    def test_typed_reference_parameters_and_call_by_value(self):
        self.assertEqual(execute(
            'func write(r:ref[int], value:int) = { r := value }\n'
            'func redirect(r:ref[int]) = { let local = 99\nr = ref local\nr := 100 }\n'
            'let a = 1\nlet r = ref a\nwrite(r, 20)\nredirect(r)\nprint(a)\n'
            'write(ref a, 30)\nprint(a)'
        ), ['20', '30'])

    def test_reassigning_reference_changes_its_target_only(self):
        self.assertEqual(execute(
            'let a = 1\nlet b = 2\nlet r = ref a\nlet alias = r\n'
            'r = ref b\nr := 30\nalias := 20\nprint(a)\nprint(b)'
        ), ['20', '30'])

    def test_reference_to_reference_updates_reference_variable(self):
        self.assertEqual(execute(
            'let a = 1\nlet b = 2\nlet r:ref[int] = ref a\n'
            'let rr:ref[ref[int]] = ref r\nrr := ref b\nr := 9\nprint(a)\nprint(b)'
        ), ['1', '9'])

    def test_references_to_lists_and_functions(self):
        self.assertEqual(execute(
            'let values:list[int] = []\nlet r:ref[list[int]] = ref values\nr := [1, 2]\nprint(values)\n'
            'let f = lambda (x:int) -> x + 1\nlet rf:ref[fn(int)->int] = ref f\n'
            'rf := lambda (x:int) -> x * 2\nprint(f(3))'
        ), ['[1, 2]', '6'])

    def test_mutation_evaluates_target_before_value_and_retains_selected_location(self):
        self.assertEqual(execute(
            'let a = 1\nlet b = 2\nlet r = ref a\n'
            'func target():ref[int] = { print("target")\nreturn r }\n'
            'func value():int = { print("value")\nr = ref b\nreturn 20 }\n'
            'target() := value()\nprint(a)\nprint(b)\nr := 30\nprint(b)'
        ), ['target', 'value', '20', '2', '30'])

    def test_reference_mutation_composes_with_map_and_closures(self):
        self.assertEqual(execute(
            'let total = 0\nlet r = ref total\n'
            'func add(x:int):int = { r := total + x\nreturn total }\n'
            'print(map(add, [1, 2, 3]))\nprint(total)'
        ), ['[1, 3, 6]', '6'])

    def test_invalid_references_and_mutations_are_type_errors(self):
        cases = [
            'let r = ref 10', 'let r = ref missing', 'let a = 1\nlet r = ref (a + 1)',
            'let r = ref [1]', 'func f():int = { return 1 }\nlet r = ref f()',
            'let r = ref map', 'let a = 1\na := 20', '1 := 20',
            'let a = 1\nlet r = ref a\nr := true',
            'let a = 1\nlet r:ref[string] = ref a',
            'let a = 1\nlet r = ref a\nr = 2',
            'let a = 1\nlet r = ref a\nfunc f() = {}\nr := f()',
            'let a = 1\nlet r = ref a\nlet rr = ref r\nrr := 10',
            'let a = []\nlet r:ref[list[int]] = ref a',
            'let a:list[int] = []\nlet r:ref[list[bool]] = ref a',
            'func write(r:ref[string]) = { r := "x" }\nlet a = 1\nwrite(ref a)',
            'func f():ref[int] = { let x = true\nreturn ref x }',
        ]
        for source in cases:
            with self.subTest(source=source), self.assertRaises(TypeError):
                prepare(source)

    def test_invalid_reference_operations_are_controlled_if_checker_is_bypassed(self):
        for source in ['let r = ref 1', 'let r = ref missing', 'let a = 1\na := 2']:
            program = Parser(Lexer(source).scan_tokens()).parse()
            with self.subTest(source=source), self.assertRaises(RuntimeError):
                Interpreter().run(program)
