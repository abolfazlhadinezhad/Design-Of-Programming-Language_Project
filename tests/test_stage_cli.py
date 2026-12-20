import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class StageCLITests(unittest.TestCase):
    def run_source(self, source, *flags):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'program.nit'
            path.write_text(source, encoding='utf-8')
            return subprocess.run([sys.executable, '-m', 'nitlang', str(path), *flags],
                                  capture_output=True, text=True)

    def test_tokens_stop_before_parsing(self):
        result = self.run_source('let = 1', '--lexer')
        self.assertEqual(result.returncode, 0)
        self.assertIn('EOF', result.stdout)

    def test_surface_and_core_ast_stop_before_checking(self):
        source = 'print(false and missing)'
        surface = self.run_source(source, '--parser')
        core = self.run_source(source, '--desugar')
        self.assertEqual((surface.returncode, core.returncode), (0, 0))
        self.assertIn('And(', surface.stdout)
        self.assertIn('ConditionalExpression(', core.stdout)
        self.assertNotIn('And(', core.stdout)
        checked = self.run_source(source, '--checker')
        self.assertEqual((checked.returncode, checked.stdout), (1, ''))
        self.assertIn('Type Error', checked.stderr)

    def test_checker_never_evaluates_program(self):
        result = self.run_source('let n = 1 / 0\nprint(n)', '--check')
        self.assertEqual(result.returncode, 0)
        self.assertIn('Type check: OK', result.stdout)
        self.assertIn('n: int', result.stdout)

    def test_trace_and_execution_have_independent_outputs(self):
        source = 'let n = 2\nprint(n + 3)'
        for flags in [(), ('--vm',)]:
            result = self.run_source(source, *flags)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '5\n', ''))
        trace = self.run_source(source, '--vm-trace')
        self.assertEqual(trace.returncode, 0)
        self.assertIn('STACK BEFORE', trace.stdout)
        self.assertIn('PRINT', trace.stdout)
        self.assertNotIn('5', trace.stdout.splitlines())
        self.assertEqual(self.run_source(source, '--tokens', '--vm').returncode, 2)
