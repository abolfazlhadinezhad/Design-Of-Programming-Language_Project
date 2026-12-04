import unittest

from nitlang.environment import Environment
from nitlang.memory import Cell, Reference


class MemoryTests(unittest.TestCase):
    def test_reference_value_points_to_an_existing_location(self):
        cell = Cell(10)
        first, second = Reference(cell), Reference(cell)
        self.assertIs(first.target, second.target)
        first.target.value = 20
        self.assertEqual(cell.value, 20)
        self.assertEqual(second.target.value, 20)

    def test_variable_name_location_and_value_are_distinct(self):
        scope = Environment()
        scope.define('a', 10)
        self.assertIsInstance(scope.values['a'], Cell)
        self.assertEqual(scope.values['a'].value, 10)

    def test_ordinary_variables_get_independent_locations(self):
        scope = Environment()
        scope.define('a', 10)
        scope.define('b', scope.values['a'].value)
        self.assertIsNot(scope.values['a'], scope.values['b'])
        self.assertTrue(scope.assign('b', 20))
        self.assertEqual(scope.values['a'].value, 10)

    def test_assignment_keeps_location_identity(self):
        scope = Environment()
        scope.define('a', 10)
        location = scope.values['a']
        scope.assign('a', 20)
        self.assertIs(scope.values['a'], location)
        self.assertEqual(location.value, 20)

    def test_capture_copies_names_but_shares_locations(self):
        parent = Environment()
        parent.define('a', 10)
        scope = Environment(parent)
        captured = scope.capture()
        scope.define('a', 'shadow')
        self.assertIs(captured.find('a').values['a'], parent.values['a'])
        captured.assign('a', 20)
        self.assertEqual(parent.values['a'].value, 20)
        self.assertEqual(scope.values['a'].value, 'shadow')

    def test_captured_local_location_survives_scope_lifetime(self):
        def capture_local():
            scope = Environment()
            scope.define('local', 7)
            return scope.capture()
        captured = capture_local()
        self.assertTrue(captured.assign('local', 8))
        self.assertEqual(captured.values['local'].value, 8)
        self.assertFalse(captured.assign('missing', 1))
