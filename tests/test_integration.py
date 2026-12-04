from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from nitlang.compiler import Compiler
from nitlang.errors import TypeError
from nitlang.vm import VirtualMachine
from tests.support import execute, prepare


ROOT = Path(__file__).resolve().parents[1]


class IntegrationTests(unittest.TestCase):
    def test_closures_locals_and_reference_mutation_with_varied_inputs(self):
        for first, second in [(3, 20), (0, 7), (17, 2)]:
            source = f'''func make(seed:int) = {{
let stored = seed
let address = ref stored
func change(delta:int):int = {{ address := stored + delta
return stored }}
return change
}}
let left = make({first})
let right = make({second})
print(left(2))
print(right(5))
print(left(3))'''
            with self.subTest(first=first, second=second):
                self.assertEqual(execute(source), [str(first + 2), str(second + 5), str(first + 5)])

    def test_function_reference_and_match_assignment(self):
        self.assertEqual(execute('let amount = 7\n'
                                 'func change(target:ref[int], command:string):int = {\n'
                                 'target := match command { "double" -> amount * 2\n_ -> amount + 1 }\n'
                                 'return amount }\nprint(change(ref amount, "double"))\n'
                                 'print(change(ref amount, "next"))'), ['14', '15'])

    def test_list_lambda_function_and_match(self):
        self.assertEqual(execute('func describe(n:int):string = { return match n {\n'
                                 '0 -> "zero"\n3 -> "three"\n_ -> "other" } }\n'
                                 'let values = [3, 0, 9, 3]\n'
                                 'print(map(lambda (n:int) -> describe(n), values))'), ['[three, zero, other, three]'])

    def test_recursion_with_match_expression_and_boundary(self):
        self.assertEqual(execute('func product(n:int):int = { return match n {\n'
                                 '0 -> 1\n_ -> n * product(n - 1) } }\n'
                                 'print(product(0))\nprint(product(6))'), ['1', '720'])

    def test_match_closure_retains_function_parameter(self):
        self.assertEqual(execute('func make(base:int) = { return lambda (n:int) -> match n {\n'
                                 '0 -> base\n_ -> base + n } }\nlet left = make(11)\nlet right = make(30)\n'
                                 'print(left(0))\nprint(right(2))\nprint(left(4))'), ['11', '32', '15'])

    def test_match_can_return_a_reference_without_copying_its_location(self):
        self.assertEqual(execute('let a = 3\nlet b = 9\n'
                                 'let selected = match false { true -> ref a\n_ -> ref b }\n'
                                 'selected := 20\nprint(a)\nprint(b)'), ['3', '20'])

    def test_match_result_object_join_and_dynamic_dispatch(self):
        self.assertEqual(execute('''class Outcome { func code():int = { return 1 } }
class Accepted extends Outcome { func code():int = { return 9 } }
func choose(n:int) = { return match n { 0 -> new Outcome()
_ -> new Accepted() } }
let outcome:Outcome = choose(7)
print(outcome.code())'''), ['9'])

    def test_inheritance_exception_and_match_with_different_class_names(self):
        self.assertEqual(execute('''class Reader { func read(n:int):int = { return n } }
class StrictReader extends Reader {
func read(n:int):int = { if n < 0 then { throw "below zero" }
return match n { 0 -> 10
_ -> n * 3 } }
}
let device:Reader = new StrictReader()
print(device.read(0))
print(device.read(4))
try { print(device.read(0 - 2)) } catch issue { print(issue) }'''), ['10', '12', 'below zero'])

    def test_exception_from_selected_match_branch_reaches_nearest_handler(self):
        self.assertEqual(execute('func fail():int = { throw "selected" }\n'
                                 'try { print(match true { true -> fail()\n_ -> 4 }) }\n'
                                 'catch e { print(e) }'), ['selected'])

    def test_match_desugaring_in_field_assignment_and_constructor_arguments(self):
        self.assertEqual(execute('''class Box {
let active:bool
func init(active:bool) = { this.active = active }
}
let b = new Box(match (true and true) { true -> false and true
_ -> true })
print(b.active)
b.active = match false { true -> false
_ -> true and true }
print(b.active)'''), ['false', 'true'])

    def test_vm_and_interpreter_agree_on_integrated_desugared_programs(self):
        for limit in [0, 1, 4, 6]:
            source = (f'let total = 0\nfor row in range(0, {limit}) {{ let column = 0\n'
                      'while column < row do { total = total + row\ncolumn = column + 1 } }\n'
                      'if total >= 0 and true then { print(total) } else { print(0) }\n'
                      '{ let total = "local"\nprint(total) }\nprint(total)')
            output = []
            VirtualMachine(output.append).run(Compiler().compile(prepare(source)))
            with self.subTest(limit=limit):
                self.assertEqual(output, execute(source))

    def test_combined_type_errors_fail_before_runtime(self):
        cases = ['func label(n:int):string = { return match n { 0 -> "zero"\n_ -> 1 } }',
                 'class A { let n:int }\nlet a = new A()\na.n = match true { _ -> "bad" }',
                 'let a = 1\nlet r = ref a\nr := match 1 { _ -> true }',
                 'class A { func f():int = { return 1 } }\n'
                 'class B extends A { func f():bool = { return true } }']
        for source in cases:
            with self.subTest(source=source), self.assertRaises(TypeError):
                prepare('print("must not execute")\n' + source)


class PDFAndIntegrationCLITests(unittest.TestCase):
    def run_source(self, source, *flags):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'program.nit'
            path.write_text(source, encoding='utf-8')
            return subprocess.run([sys.executable, '-m', 'nitlang', str(path), *flags], cwd=ROOT,
                                  capture_output=True, text=True, check=False)

    def test_phase_six_examples_run_through_the_real_cli(self):
        outputs = {
            '11_match.nit': 'two\n',
            '12_integration.nit': '[6, 8, 11]\n7\nnegative input\n[zero, positive]\n',
            '14_vm_integration.nit': '14\nlocal\n14\n',
        }
        for name, expected in outputs.items():
            flags = [[], ['--vm']] if name == '14_vm_integration.nit' else [[]]
            for backend in flags:
                result = subprocess.run([sys.executable, '-m', 'nitlang', str(ROOT / 'examples' / name), *backend],
                                        cwd=ROOT, capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected)
                self.assertEqual(result.stderr, '')

    def test_all_runnable_pdf_language_examples_in_one_real_program(self):
        result = subprocess.run([sys.executable, '-m', 'nitlang', 'examples/13_pdf_examples.nit'], cwd=ROOT,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'true\ntrue\nAli\n70\n20\n10\nsmall\n10\n30\n120\n'
                                        '10\n[2, 4, 6, 8]\n8\n20\n0\n1\n2\n3\n4\nfalse\n3\n4\nWoof\ninvalid value\n')
        self.assertEqual(result.stderr, '')

    def test_pdf_invalid_programs_report_real_errors(self):
        cases = [('print("hello" - 10)', 'Type Error'), ('let x:int = "hello"', 'Type Error'),
                 ('func add(a:int, b:int):int = { return a + b }\nadd(10, "hello")', 'Type Error'),
                 ('print(notDefined)', 'Type Error'), ('print(10 / 0)', 'Runtime Error')]
        for source, category in cases:
            result = self.run_source(source)
            self.assertEqual(result.returncode, 1)
            self.assertIn(category, result.stderr)
            self.assertNotIn('Traceback', result.stderr)

    def test_match_errors_in_unselected_branches_prevent_all_output(self):
        for expression in ['match 1 { 1 -> 2\n_ -> "bad" }', 'match 1 { 1 -> 2 }',
                           'match true { 1 -> 2\n_ -> 3 }']:
            result = self.run_source('print("start")\nprint(' + expression + ')')
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, '')
            self.assertIn('Type Error', result.stderr)
            self.assertNotIn('Traceback', result.stderr)

    def test_vm_and_listing_reject_match_before_any_source_output(self):
        for flag in ['--vm', '--bytecode']:
            result = self.run_source('print("start")\nprint(match 2 { _ -> 3 })', flag)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, '')
            self.assertIn('Unsupported Feature', result.stderr)
            self.assertIn('match expressions', result.stderr)
            self.assertNotIn('Traceback', result.stderr)
