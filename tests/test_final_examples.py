from pathlib import Path
import unittest

from nitlang.compiler import Compiler
from nitlang.vm import VirtualMachine
from tests.support import execute, prepare


ROOT = Path(__file__).resolve().parents[1]


def both_backends(source):
    output = []
    VirtualMachine(output.append).run(Compiler().compile(prepare(source)))
    return execute(source), output


class FinalExampleTests(unittest.TestCase):
    def test_assignment_example(self):
        source = (ROOT / 'examples/15_hoare_assignment.nit').read_text(encoding='utf-8')
        self.assertEqual(both_backends(source), (['12'], ['12']))

    def test_assignment_with_varied_initial_states(self):
        for initial in [0, 7, 23, 999]:
            with self.subTest(initial=initial):
                source = f'let x = {initial}\nx = x + 5\nprint(x)'
                expected = [str(initial + 5)]
                self.assertEqual(both_backends(source), (expected, expected))

    def test_loop_example_and_boundaries(self):
        template = (ROOT / 'examples/16_hoare_loop.nit').read_text(encoding='utf-8')
        for n in [0, 1, 5, 12]:
            with self.subTest(n=n):
                expected = [str(n * (n + 1) // 2)]
                self.assertEqual(both_backends(template.replace('let n = 5', f'let n = {n}')), (expected, expected))

    def test_semantics_examples(self):
        source = (ROOT / 'examples/17_semantics.nit').read_text(encoding='utf-8')
        self.assertEqual(execute(source), ['18', '9', '4', 'positive', '9', '-3'])
