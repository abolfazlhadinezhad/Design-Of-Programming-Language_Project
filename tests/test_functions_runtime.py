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

    def test_later_declaration_does_not_change_named_function_capture(self):
        self.assertEqual(execute(
            'let x = 10\n{\nfunc read():int = { return x }\n'
            'print(read())\nlet x = "local"\nprint(read())\n}'
        ), ["10", "10"])

    def test_later_declaration_does_not_change_lambda_capture(self):
        self.assertEqual(execute(
            'let x = 10\n{\nlet read = lambda () -> x\n'
            'let x = "local"\nprint(read())\n}'
        ), ["10"])

    def test_capture_freezes_names_in_all_enclosing_scopes(self):
        self.assertEqual(execute(
            'let x = 10\n{\nlet read:fn()->int = lambda () -> 0\n'
            '{\nread = lambda () -> x\n}\nlet x = "local"\nprint(read())\n}'
        ), ["10"])

    def test_captured_assignment_updates_original_binding_despite_later_shadow(self):
        self.assertEqual(execute(
            'let x = 10\n{\nfunc increment():int = { x = x + 1\nreturn x }\n'
            'let x = "local"\nprint(increment())\nprint(x)\n}\nprint(x)'
        ), ["11", "local", "11"])

    def test_captured_bindings_observe_later_assignments(self):
        self.assertEqual(execute(
            'let x = 1\nlet read = lambda () -> x\nx = 9\nprint(read())'
        ), ["9"])

    def test_named_closures_keep_independent_mutable_environments(self):
        self.assertEqual(execute(
            'func makeCounter(start:int) = {\n'
            'func next():int = { start = start + 1\nreturn start }\nreturn next\n}\n'
            'let a = makeCounter(0)\nlet b = makeCounter(10)\n'
            'print(a())\nprint(a())\nprint(b())\nprint(a())'
        ), ["1", "2", "11", "3"])

    def test_return_unwinds_loop_and_skips_remaining_body(self):
        self.assertEqual(execute(
            'func first(n:int):int = {\nwhile n > 0 do { { return n } }\n'
            'return 0\n}\nprint(first(7))\nprint(first(0))'
        ), ["7", "0"])

    def test_bare_return_exits_void_function(self):
        self.assertEqual(execute(
            'func stop():void = { if true then { return }\nprint("unreachable") }\n'
            'stop()\nprint("done")'
        ), ["done"])

    def test_recursive_frames_retain_locals_after_nested_call(self):
        self.assertEqual(execute(
            'func sum(n:int):int = {\nlet saved = n\n'
            'if n == 0 then { return 0 }\nlet rest = sum(n - 1)\n'
            'return saved + rest\n}\nprint(sum(4))'
        ), ["10"])

    def test_unbounded_recursion_is_a_language_runtime_error(self):
        with self.assertRaisesRegex(RuntimeError, "maximum call depth exceeded"):
            execute('func forever():int = { return forever() }\nforever()')

    def test_first_class_call_targets_and_callee_evaluation_order(self):
        self.assertEqual(execute(
            'func mark(text:string):int = { print(text)\nreturn 2 }\n'
            'func build() = { print("callee")\nreturn lambda (x:int) -> x + 1 }\n'
            '(build())(mark("argument"))\n'
            'print((lambda (x:int) -> x * 2)(5))'
        ), ['callee', 'argument', '10'])

    def test_named_functions_can_be_stored_returned_and_passed(self):
        self.assertEqual(execute(
            'func inc(x:int):int = { return x + 1 }\n'
            'func identity(f:fn(int)->int):fn(int)->int = { return f }\n'
            'let alias = inc\nlet returned = identity(alias)\nprint(returned(3))'
        ), ['4'])


if __name__ == "__main__":
    unittest.main()
