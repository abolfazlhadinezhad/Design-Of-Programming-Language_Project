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

    def test_nested_empty_lists_join_structurally_in_both_orders(self):
        check('let a:list[list[list[int]]] = [[[]], [[1]]]\n'
              'let b:list[list[list[int]]] = [[[1]], [[]]]\n'
              'let c = [[[]], [[1]], [[2, 3]]]')

    def test_nested_list_return_types_are_inferred_structurally(self):
        check('func rows(empty:bool) = {\n'
              'if empty then { return [[]] } else { return [[1]] }\n}\n'
              'let values:list[list[int]] = rows(false)')

    def test_invalid_phase_two_programs_are_rejected_before_execution(self):
        cases = {
            'too many arguments': 'func f(x:int):int = { return x }\nf(1, 2)',
            'non callable': 'let value = 1\nvalue()',
            'duplicate parameters': 'func f(x:int, x:int):int = { return x }',
            'duplicate lambda parameters': 'let f = lambda (x:int, x:int) -> x',
            'void parameter': 'func f(x:void) = {}',
            'void initializer': 'func f() = {}\nlet value = f()',
            'void print': 'func f() = {}\nprint(f())',
            'void list element': 'func f() = {}\nlet values = [f()]',
            'void lambda result': 'func f() = {}\nlet g = lambda () -> f()',
            'bare return from int function': 'func f():int = { return }',
            'value return from void function': 'func f():void = { return 1 }',
            'inconsistent inferred returns':
                'func f(b:bool) = { if b then { return 1 } else { return "x" } }',
            'missing return path': 'func f(b:bool):int = { if b then { return 1 } }',
            'mixed bare and value returns':
                'func f(b:bool) = { if b then { return 1 } else { return } }',
            'nested function return is not outer return':
                'func f():int = { func inner():int = { return 1 } }',
            'local variable escapes': 'func f():int = { let x = 1\nreturn x }\nprint(x)',
            'later variable is not in lexical scope': 'func f():int = { return x }\nlet x = 1',
            'wrong function parameter signature':
                'func apply(f:fn(int)->int):int = { return f(1) }\n'
                'apply(lambda (x:string) -> x)',
            'wrong returned function signature':
                'func f():fn(int)->int = { return lambda (x:int) -> true }',
            'wrong closure argument':
                'func make(x:int) = { return lambda (y:int) -> x + y }\nmake(1)(true)',
            'wrong function reassignment':
                'let f = lambda (x:int) -> x\nf = lambda (x:int) -> true',
            'mixed bool and int list': 'let values = [true, 1]',
            'incompatible nested lists': 'let values = [[[]], [[1]], [[true]]]',
            'incompatible list assignment': 'let values:list[int] = []\nvalues = [true]',
            'empty list does not erase known element type':
                'let values = [[], [1], ["x"]]',
            'map wrong arity': 'map(lambda (x:int) -> x)',
            'map too many arguments': 'map(lambda (x:int) -> x, [], [])',
            'map non function': 'map(1, [])',
            'map non list': 'map(lambda (x:int) -> x, 1)',
            'map zero parameter callback': 'map(lambda () -> 1, [])',
            'map two parameter callback': 'map(lambda (x:int, y:int) -> x + y, [])',
            'map void callback': 'func f(x:int) = {}\nmap(f, [])',
            'map empty but typed list mismatch':
                'let values:list[string] = []\nmap(lambda (x:int) -> x, values)',
        }
        for title, source in cases.items():
            with self.subTest(case=title), self.assertRaises(TypeError):
                check(source)


if __name__ == "__main__":
    unittest.main()
