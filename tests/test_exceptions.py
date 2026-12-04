import unittest

from nitlang.errors import RuntimeError, SyntaxError, TypeError
from tests.support import execute, prepare


class ExceptionTests(unittest.TestCase):
    def test_pdf_exception_in_called_function(self):
        self.assertEqual(execute('func riskyOperation() = { throw "invalid value" }\n'
                                 'try { riskyOperation() } catch e { print(e) }'), ['invalid value'])

    def test_throw_in_same_block_skips_remaining_statements(self):
        self.assertEqual(execute('try { print("before")\nthrow "problem"\nprint("skipped") }\n'
                                 'catch e { print(e) }\nprint("after")'), ['before', 'problem', 'after'])

    def test_nearest_nested_handler_and_rethrow(self):
        self.assertEqual(execute('''try {
try { throw "inner" } catch e { print(e)
throw "outer" }
print("skipped")
} catch error { print(error) }'''), ['inner', 'outer'])

    def test_handled_inner_exception_does_not_reach_outer_handler(self):
        self.assertEqual(execute('try { try { throw "inner" } catch e { print(e) }\n'
                                 'print("continue") } catch e { print("wrong") }'), ['inner', 'continue'])

    def test_try_without_exception_does_not_execute_handler(self):
        self.assertEqual(execute('try { print("ok") } catch e { print("wrong") }'), ['ok'])

    def test_return_is_not_caught_as_an_exception(self):
        self.assertEqual(execute('func f():int = { try { return 7 } catch e { return 9 } }\nprint(f())'), ['7'])

    def test_return_from_handler_and_throwing_value_function(self):
        self.assertEqual(execute('func fail():int = { throw "failure" }\n'
                                 'func recover():int = { try { return fail() } catch e { return 42 } }\n'
                                 'print(recover())'), ['42'])

    def test_return_or_throw_is_a_terminating_function_path(self):
        self.assertEqual(execute('func positive(n:int) = { if n > 0 then { return n } else { throw "nonpositive" } }\n'
                                 'print(positive(2))\ntry { print(positive(0)) } catch e { print(e) }'),
                         ['2', 'nonpositive'])

    def test_handler_binding_is_local_can_shadow_and_can_be_captured(self):
        self.assertEqual(execute('let e = "outer"\nlet read:fn()->string = lambda () -> ""\n'
                                 'try { throw "captured" } catch e { read = lambda () -> e }\n'
                                 'print(e)\nprint(read())'), ['outer', 'captured'])
        with self.assertRaises(TypeError):
            prepare('try {} catch e {}\nprint(e)')

    def test_try_block_locals_do_not_leak_into_handler(self):
        with self.assertRaises(TypeError):
            prepare('try { let x = 1\nthrow "error" } catch e { print(x) }')

    def test_runtime_errors_are_distinct_from_explicit_throw(self):
        with self.assertRaisesRegex(RuntimeError, 'division by zero'):
            execute('try { print(1 / 0) } catch e { print("must not catch") }')

    def test_uncaught_exception_is_a_controlled_language_error(self):
        with self.assertRaisesRegex(RuntimeError, 'uncaught exception: unhandled') as caught:
            execute('func fail() = { throw "unhandled" }\nfail()')
        self.assertEqual((caught.exception.line, caught.exception.column), (1, 17))

    def test_memory_effects_before_throw_are_not_rolled_back(self):
        self.assertEqual(execute('let x = 0\nlet r = ref x\n'
                                 'try { r := 9\nthrow "stop"\nr := 100 } catch e { print(x) }'), ['9'])

    def test_constructor_and_overridden_method_can_throw(self):
        self.assertEqual(execute('''class A { func run() = {} }
class B extends A { func run() = { throw "method" } }
class Risky { func init() = { throw "constructor" } }
try { let a:A = new B()
a.run() } catch e { print(e) }
try { let r = new Risky() } catch e { print(e) }'''), ['method', 'constructor'])

    def test_desugaring_runs_inside_try_handler_and_methods(self):
        self.assertEqual(execute('try { for i in range(0, 2) { if i == 1 and true then { throw "stop" }\n'
                                 'print(i) } } catch e { for j in range(3, 5) { print(j) } }'), ['0', '3', '4'])

    def test_exception_from_map_callback_unwinds_to_handler(self):
        self.assertEqual(execute('func check(n:int):int = { if n == 2 then { throw "two" }\n'
                                 'print(n)\nreturn n }\ntry { print(map(check, [1, 2, 3])) } catch e { print(e) }'),
                         ['1', 'two'])

    def test_exception_in_argument_prevents_callee_body_execution(self):
        self.assertEqual(execute('func fail():int = { throw "argument" }\n'
                                 'func unused(n:int) = { print("must not execute") }\n'
                                 'try { unused(fail()) } catch e { print(e) }'), ['argument'])

    def test_invalid_payload_and_handler_programs_fail_statically(self):
        for source in ['throw 1', 'throw true', 'throw ["x"]',
                       'try {} catch e { e = 1 }', 'try {} catch e { print(1 + e) }',
                       'try { throw 1 } catch e {}',
                       'func f():int = { try { return 1 } catch e { print(e) } }']:
            with self.subTest(source=source), self.assertRaises(TypeError):
                prepare(source)

    def test_try_requires_handler_and_throw_requires_payload(self):
        for source in ['try {}', 'try {} catch {}', 'throw', 'try {} finally {}']:
            with self.subTest(source=source), self.assertRaises(SyntaxError):
                prepare(source)
