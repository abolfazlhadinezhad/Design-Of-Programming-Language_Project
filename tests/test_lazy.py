import unittest

from nitlang.compiler import Compiler
from nitlang.errors import RuntimeError, TypeError, UnsupportedFeature
from tests.support import execute, prepare


class LazyTests(unittest.TestCase):
    def test_unused_expression_is_not_evaluated(self):
        self.assertEqual(execute('let unused = lazy(1 / 0)\nprint(7)'), ['7'])

    def test_aliases_share_the_memoized_value(self):
        source = '''let calls = 0
func calculate():int = { calls = calls + 1
return calls }
let a = lazy(calculate())
let b = a
print(calls)
print(force(a))
print(force(b))
print(calls)'''
        self.assertEqual(execute(source), ['0', '1', '1', '1'])

    def test_lexical_capture_and_nested_lazy_values(self):
        source = '''func make(x:int):lazy[lazy[int]] = {
return lazy(lazy(x + 1)) }
let x = 99
let delayed = make(4)
print(force(force(delayed)))'''
        self.assertEqual(execute(source), ['5'])

    def test_capture_observes_mutation_until_first_force(self):
        self.assertEqual(execute('let x = 1\nlet a = lazy(x)\nx = 2\n'
                                 'print(force(a))\nx = 3\nprint(force(a))'), ['2', '2'])

    def test_error_is_deferred_to_force(self):
        with self.assertRaisesRegex(RuntimeError, 'division by zero'):
            execute('let a = lazy(1 / 0)\nprint(force(a))')

    def test_caught_throw_can_be_retried(self):
        source = '''let calls = 0
func attempt():int = { calls = calls + 1
if calls == 1 then { throw "retry" }
return 7 }
let a = lazy(attempt())
try { force(a) } catch e { print(e) }
print(force(a))
print(force(a))
print(calls)'''
        self.assertEqual(execute(source), ['retry', '7', '7', '2'])

    def test_cyclic_force_is_a_controlled_runtime_error(self):
        with self.assertRaisesRegex(RuntimeError, 'cyclic lazy evaluation'):
            execute('let a = lazy(0)\na = lazy(force(a))\nforce(a)')

    def test_type_errors_are_static_even_when_unused(self):
        for source in ['let a = lazy(1 + true)', 'print(force(1))',
                       'let a:lazy[int] = lazy(false)', 'func f() = {}\nlet a = lazy(f())']:
            with self.subTest(source=source), self.assertRaises(TypeError):
                prepare(source)

    def test_desugaring_inside_lazy_and_vm_boundary(self):
        self.assertEqual(execute('print(force(lazy(false and (1 / 0 == 0))))'), ['false'])
        with self.assertRaisesRegex(UnsupportedFeature, 'lazy expressions'):
            Compiler().compile(prepare('let a = lazy(1)'))
