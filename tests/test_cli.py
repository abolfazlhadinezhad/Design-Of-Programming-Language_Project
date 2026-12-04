import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CLITests(unittest.TestCase):
    def test_runs_phase_four_pdf_examples(self):
        cases = {'examples/06_objects.nit': '3\n4\n',
                 'examples/07_inheritance.nit': 'Woof\n',
                 'examples/08_exceptions.nit': 'invalid value\n'}
        for path, output in cases.items():
            with self.subTest(path=path):
                result = subprocess.run([sys.executable, '-m', 'nitlang', path], cwd=ROOT,
                                        capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, output)
                self.assertEqual(result.stderr, '')

    def test_phase_four_static_errors_prevent_all_output(self):
        cases = [
            'let x:int = "hello"',
            'class A { let n:int }\nlet a = new A()\na.n = true',
            'class A { func f(x:int) = {} }\nlet a = new A()\na.f("wrong")',
            'class A { func init(x:int) = {} }\nlet a = new A()',
            'class A {}\nclass B {}\nlet a:A = new B()',
            'class A { func f():int = { return 1 } }\n'
            'class B extends A { func f():bool = { return true } }',
            'class A extends B {}\nclass B extends A {}',
            'try { print("inside") } catch e { throw 1 }',
        ]
        for source in cases:
            with self.subTest(source=source):
                result = self.run_source('print("start")\n' + source)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, '')
                self.assertIn('Type Error', result.stderr)
                self.assertNotIn('Traceback', result.stderr)

    def test_uncaught_exception_and_uninitialized_field_are_controlled(self):
        for source, message in [('throw "unhandled"', 'uncaught exception: unhandled'),
                                ('class A { let x:int }\nprint(new A().x)', 'uninitialized')]:
            with self.subTest(source=source):
                result = self.run_source(source)
                self.assertEqual(result.returncode, 1)
                self.assertIn('Runtime Error', result.stderr)
                self.assertIn(message, result.stderr)
                self.assertNotIn('Traceback', result.stderr)

    def test_runs_phase_three_reference_and_desugaring_examples(self):
        cases = {
            'examples/04_references.nit': '20\n30\n40\n30\n99\n',
            'examples/05_desugaring.nit': '0\n1\n2\n3\n4\nfalse\ntrue\n9\n',
        }
        for path, output in cases.items():
            with self.subTest(path=path):
                result = subprocess.run([sys.executable, '-m', 'nitlang', path], cwd=ROOT,
                                        capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, output)
                self.assertEqual(result.stderr, '')

    def test_phase_three_type_errors_prevent_all_output(self):
        cases = [
            'let a = 1\nlet r = ref a\nr := true',
            'print(false and 1)',
            'for i in range(0, "bad") { print(i) }',
            'for i in range(0, 0) { print(false and missing) }',
        ]
        for source in cases:
            with self.subTest(source=source):
                result = self.run_source('print("must not execute")\n' + source)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, '')
                self.assertIn('Type Error', result.stderr)
                self.assertNotIn('Traceback', result.stderr)

    def test_short_circuit_is_applied_by_the_cli_pipeline(self):
        result = self.run_source('print(false and (10 / 0 == 1))')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'false\n')
        self.assertEqual(result.stderr, '')

    def test_reference_errors_report_original_source_location(self):
        result = self.run_source('let a = 1\nlet r = ref a\nr := "wrong"')
        self.assertEqual(result.returncode, 1)
        self.assertIn('Type Error at 3:1:', result.stderr)

    def run_source(self, source):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "program.nit"
            path.write_text(source, encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-m", "nitlang", str(path)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

    def test_runs_example_file_from_the_command_line(self):
        result = subprocess.run(
            [sys.executable, "-m", "nitlang", "examples/01_basics.nit"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "70\n")
        self.assertEqual(result.stderr, "")

    def test_runs_phase_two_function_and_functional_examples(self):
        examples = {
            "examples/02_functions.nit": "30\nfunctions are ready\n120\n1\n",
            "examples/03_functional.nit": "10\n8\n5\n13\n[2, 4, 6, 8]\n[]\n",
        }
        for path, expected_output in examples.items():
            with self.subTest(path=path):
                result = subprocess.run(
                    [sys.executable, "-m", "nitlang", path],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected_output)
                self.assertEqual(result.stderr, "")

    def test_type_errors_in_function_programs_prevent_partial_output(self):
        result = self.run_source(
            'print("before")\nfunc add(a:int, b:int):int = { return a + b }\nadd(1, "two")'
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Type Error", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_runtime_errors_inside_eager_function_arguments_are_controlled(self):
        result = self.run_source("func ignore(value:int):int = { return 1 }\nprint(ignore(1 / 0))")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Runtime Error", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_reports_syntax_type_and_undefined_name_errors_without_tracebacks(self):
        cases = [
            ("let = 1", "Syntax Error"),
            ('print("before")\nlet x:int = "hello"', "Type Error"),
            ("print(notDefined)", "Type Error"),
        ]
        for source, category in cases:
            with self.subTest(category=category, source=source):
                result = self.run_source(source)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(category, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                if category == "Type Error" and "before" in source:
                    self.assertEqual(result.stdout, "")

    def test_reports_runtime_error_and_nonzero_status_without_traceback(self):
        result = self.run_source("print(1 / 0)")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Runtime Error", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_unbounded_recursion_reports_controlled_runtime_error(self):
        result = self.run_source('func forever():int = { return forever() }\nforever()')
        self.assertEqual(result.returncode, 1)
        self.assertIn("Runtime Error", result.stderr)
        self.assertIn("maximum call depth exceeded", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_usage_error_has_nonzero_exit_code(self):
        result = subprocess.run(
            [sys.executable, "-m", "nitlang"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage:", result.stderr)

    def test_reports_non_utf8_source_without_a_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "program.nit"
            path.write_bytes(b"print(\xff)")
            result = subprocess.run(
                [sys.executable, "-m", "nitlang", str(path)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("not valid UTF-8", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
