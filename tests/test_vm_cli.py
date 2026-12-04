from contextlib import redirect_stdout
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from nitlang.__main__ import main


ROOT = Path(__file__).resolve().parents[1]


class VMCommandLineTests(unittest.TestCase):
    def run_source(self, source, *options):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'program.nit'
            path.write_text(source, encoding='utf-8')
            return subprocess.run([sys.executable, '-m', 'nitlang', str(path), *options], cwd=ROOT,
                                  capture_output=True, text=True, check=False)

    def test_default_and_vm_backends_run_the_same_examples(self):
        for path in ['examples/01_basics.nit',
                     'examples/09_vm.nit', 'examples/10_vm_trace.nit']:
            outputs = []
            for flags in [[], ['--vm']]:
                result = subprocess.run([sys.executable, '-m', 'nitlang', path, *flags], cwd=ROOT,
                                        capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, '')
                outputs.append(result.stdout)
            self.assertEqual(outputs[0], outputs[1])

    def test_old_desugaring_example_with_references_is_explicitly_unsupported(self):
        result = subprocess.run([sys.executable, '-m', 'nitlang', 'examples/05_desugaring.nit', '--vm'], cwd=ROOT,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('Unsupported Feature', result.stderr)
        self.assertIn('references', result.stderr)

    def test_vm_example_output(self):
        result = subprocess.run([sys.executable, '-m', 'nitlang', 'examples/09_vm.nit', '--vm'], cwd=ROOT,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '10\n3\n2\n1\nvm ready\ninner\n10\nfalse\n')

    def test_listing_contains_real_compiler_output_without_execution(self):
        result = self.run_source('let x = 2\nprint(x + 3)', '--bytecode')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "0000 PUSH_CONST 2\n0001 DEFINE 'x'\n0002 LOAD 'x'\n"
                                        "0003 PUSH_CONST 3\n0004 ADD\n0005 PRINT\n0006 HALT\n")

    def test_listing_does_not_execute_runtime_error(self):
        result = self.run_source('print(1 / 0)', '--bytecode')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('DIV', result.stdout)
        self.assertEqual(result.stderr, '')

    def test_vm_runtime_error_matches_interpreter_diagnostic(self):
        results = [self.run_source('print(1 / 0)', *flags) for flags in [[], ['--vm']]]
        for result in results:
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, '')
            self.assertIn('Runtime Error', result.stderr)
            self.assertNotIn('Traceback', result.stderr)
        self.assertEqual(results[0].stderr, results[1].stderr)

    def test_unsupported_features_never_produce_partial_source_output(self):
        sources = ['func f() = {}', 'let f = lambda (x:int) -> x', 'let xs = [1]',
                   'let a = 1\nlet r = ref a', 'class A {}', 'throw "x"',
                   'try {} catch e {}', 'if false then { func f() = {} }']
        for source in sources:
            for flag in ['--vm', '--bytecode']:
                with self.subTest(source=source, flag=flag):
                    result = self.run_source('print("must not execute")\n' + source, flag)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, '')
                    self.assertIn('Unsupported Feature', result.stderr)
                    self.assertNotIn('Traceback', result.stderr)

    def test_syntax_and_type_checks_still_precede_compilation(self):
        for source, category in [('let = 1', 'Syntax Error'),
                                 ('print("start")\nlet x:int = "wrong"', 'Type Error'),
                                 ('print(false and 1)', 'Type Error')]:
            for flag in ['--vm', '--bytecode']:
                with self.subTest(source=source, flag=flag):
                    result = self.run_source(source, flag)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, '')
                    self.assertIn(category, result.stderr)

    def test_conflicting_modes_and_unknown_options_are_usage_errors(self):
        for flags in [('--vm', '--bytecode'), ('--unknown',)]:
            result = self.run_source('print(1)', *flags)
            self.assertEqual(result.returncode, 2)
            self.assertIn('usage:', result.stderr)

    def test_mode_can_precede_the_source_path(self):
        result = subprocess.run([sys.executable, '-m', 'nitlang', '--vm', 'examples/10_vm_trace.nit'], cwd=ROOT,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '5\n')

    def test_cli_vm_and_listing_do_not_fall_back_to_interpreter(self):
        path = str(ROOT / 'examples/10_vm_trace.nit')
        output = io.StringIO()
        with patch('nitlang.__main__.Interpreter.run', side_effect=AssertionError('no fallback')):
            with redirect_stdout(output):
                self.assertEqual(main([path, '--vm']), 0)
            self.assertEqual(output.getvalue(), '5\n')
            with patch('nitlang.__main__.VirtualMachine.run', side_effect=AssertionError('listing only')):
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(main([path, '--bytecode']), 0)
