import unittest
from unittest.mock import patch

from nitlang.bytecode import Instruction, OpCode
from nitlang.compiler import Compiler
from nitlang.errors import RuntimeError
from nitlang.vm import VirtualMachine
from tests.support import execute, prepare


def execute_vm(source, trace=None):
    code = Compiler().compile(prepare(source))
    output = []
    vm = VirtualMachine(output.append, trace)
    vm.run(code)
    return output


class VirtualMachineTests(unittest.TestCase):
    def test_literals_and_print_format_match_interpreter(self):
        source = 'print(123)\nprint(true)\nprint(false)\nprint("hello")\nprint("a\\nb")'
        self.assertEqual(execute_vm(source), execute(source))

    def test_precedence_and_every_arithmetic_operator(self):
        source = 'print(2 + 3 * 4)\nprint((2 + 3) * 4)\nprint(12 - 5 - 2)\nprint(17 / 3)'
        self.assertEqual(execute_vm(source), ['14', '20', '5', '5'])
        self.assertEqual(execute_vm(source), execute(source))

    def test_division_truncates_toward_zero_without_float_conversion(self):
        source = ('print((0 - 7) / 2)\nprint(7 / (0 - 2))\nprint((0 - 7) / (0 - 2))\n'
                  'print(999999999999999999999999999999999999999999999999999999999 / 7)')
        self.assertEqual(execute_vm(source), execute(source))

    def test_every_comparison_and_matching_primitive_equality(self):
        source = ('print(1 < 2)\nprint(3 > 4)\nprint(3 <= 3)\nprint(4 >= 3)\n'
                  'print(5 == 5)\nprint(5 != 5)\nprint(true == false)\n'
                  'print("same" == "same")\nprint("a" != "b")')
        self.assertEqual(execute_vm(source), execute(source))

    def test_variables_assignment_and_nearest_enclosing_binding(self):
        source = 'let x = 1\n{ { x = x + 4 } }\nprint(x)'
        self.assertEqual(execute_vm(source), ['5'])

    def test_block_shadowing_with_different_types(self):
        source = 'let x = 1\n{ let x = "inner"\n{ print(x) }\nx = "changed"\nprint(x) }\nprint(x)'
        self.assertEqual(execute_vm(source), execute(source))

    def test_shadow_initializer_sees_outer_variable(self):
        self.assertEqual(execute_vm('let x = 2\n{ let x = x + 1\nprint(x) }\nprint(x)'), ['3', '2'])

    def test_if_else_and_if_without_else(self):
        source = ('if true then { print(1) } else { print(2) }\n'
                  'if false then { print(3) } else { print(4) }\n'
                  'if false then { print(5) }\nprint(6)')
        self.assertEqual(execute_vm(source), ['1', '4', '6'])

    def test_while_recreates_block_locals_each_iteration(self):
        source = 'let i = 0\nwhile i < 3 do { let saved = i\nprint(saved)\ni = i + 1 }'
        self.assertEqual(execute_vm(source), execute(source))

    def test_empty_while_and_empty_for(self):
        source = 'while false do { print(1) }\nfor i in range(2, 2) { print(i) }\nfor i in range(5, 0) {}'
        self.assertEqual(execute_vm(source), [])

    def test_for_after_desugaring_and_nested_shadowing(self):
        source = ('let i = 99\nfor i in range(0, 2) { for j in range(2, 4) { print(i * 10 + j) } }\n'
                  'print(i)')
        self.assertEqual(execute_vm(source), ['2', '3', '12', '13', '99'])

    def test_range_bounds_are_snapshots_and_iterator_writes_do_not_change_progress(self):
        source = 'let end = 3\nfor i in range(0, end) { print(i)\nend = 0\ni = 99 }'
        self.assertEqual(execute_vm(source), execute(source))

    def test_lowered_and_short_circuits_but_true_rhs_is_evaluated(self):
        self.assertEqual(execute_vm('print(false and (10 / 0 == 1))\nprint(true and 2 < 3)'), ['false', 'true'])
        with self.assertRaisesRegex(RuntimeError, 'division by zero'):
            execute_vm('print(true and (10 / 0 == 1))')

    def test_division_error_has_the_same_message_and_source_position(self):
        errors = []
        for backend in [execute, execute_vm]:
            with self.assertRaises(RuntimeError) as caught:
                backend('print(10 / 0)')
            errors.append(str(caught.exception))
        self.assertEqual(errors[0], errors[1])

    def test_differential_execution_of_varied_loop_programs(self):
        for start, end, factor in [(0, 5, 2), (2, 7, 3), (4, 4, 9), (5, 2, 1), (-3, 2, 4)]:
            literal = str(start) if start >= 0 else f'(0 - {abs(start)})'
            source = (f'let total = 0\nfor n in range({literal}, {end}) {{ total = total + n * {factor} }}\n'
                      'if total > 0 then { print(total) } else { print(0 - total) }')
            with self.subTest(start=start, end=end, factor=factor):
                self.assertEqual(execute_vm(source), execute(source))

    def test_vm_never_calls_tree_walk_interpreter(self):
        with patch('nitlang.interpreter.Interpreter.run', side_effect=AssertionError('no fallback')):
            self.assertEqual(execute_vm('let x = 2\nprint(x + 3)'), ['5'])

    def test_trace_records_real_pc_and_stack_before_each_instruction(self):
        trace = []
        output = execute_vm('let x = 2\nprint(x + 3)', lambda pc, ins, stack: trace.append((pc, stack)))
        self.assertEqual(output, ['5'])
        self.assertEqual(trace, [(0, ()), (1, (2,)), (2, ()), (3, (2,)), (4, (2, 3)), (5, (5,)), (6, ())])

    def test_empty_program_and_vm_reuse_reset_all_execution_state(self):
        vm = VirtualMachine(lambda value: None)
        vm.run(Compiler().compile(prepare('let x = 1')))
        vm.run(Compiler().compile([]))
        self.assertEqual(vm.stack, [])
        self.assertEqual(vm.scopes, [{}])


class InvalidBytecodeTests(unittest.TestCase):
    def test_malformed_instruction_lists_fail_before_execution(self):
        halt = Instruction(OpCode.HALT)
        cases = [None, [], [None], [Instruction('UNKNOWN'), halt],
                 [Instruction(OpCode.PUSH_CONST, None), halt],
                 [Instruction(OpCode.PUSH_CONST, []), halt],
                 [Instruction(OpCode.PUSH_CONST, 1.5), halt],
                 [Instruction(OpCode.LOAD, 3), halt], [Instruction(OpCode.DEFINE, ''), halt],
                 [Instruction(OpCode.STORE), halt], [Instruction(OpCode.JUMP, -1), halt],
                 [Instruction(OpCode.JUMP, 2), halt], [Instruction(OpCode.JUMP, True), halt],
                 [Instruction(OpCode.JUMP_IF_FALSE, None), halt],
                 [Instruction(OpCode.PRINT, 1), halt], [Instruction(OpCode.HALT, 1)],
                 [Instruction(OpCode.PUSH_CONST, 1), Instruction(OpCode.PRINT)]]
        for code in cases:
            output = []
            with self.subTest(code=code), self.assertRaisesRegex(RuntimeError, 'invalid bytecode'):
                VirtualMachine(output.append).run(code)
            self.assertEqual(output, [])

    def test_invalid_stack_scope_and_variable_states_are_controlled(self):
        cases = [
            [(OpCode.PRINT, None)], [(OpCode.ADD, None)], [(OpCode.JUMP_IF_FALSE, 1)],
            [(OpCode.LOAD, 'missing')], [(OpCode.STORE, 'missing')],
            [(OpCode.EXIT_SCOPE, None)], [(OpCode.ENTER_SCOPE, None)],
            [(OpCode.PUSH_CONST, 1)],
            [(OpCode.PUSH_CONST, 1), (OpCode.JUMP_IF_FALSE, 2)],
            [(OpCode.PUSH_CONST, True), (OpCode.PUSH_CONST, 1), (OpCode.ADD, None)],
            [(OpCode.PUSH_CONST, 1), (OpCode.PUSH_CONST, True), (OpCode.EQ, None)],
            [(OpCode.PUSH_CONST, 'a'), (OpCode.PUSH_CONST, 'b'), (OpCode.LT, None)],
            [(OpCode.PUSH_CONST, 1), (OpCode.DEFINE, 'x'), (OpCode.PUSH_CONST, 2), (OpCode.DEFINE, 'x')],
            [(OpCode.PUSH_CONST, 1), (OpCode.DEFINE, 'x'), (OpCode.PUSH_CONST, True), (OpCode.STORE, 'x')],
        ]
        for raw in cases:
            code = [Instruction(opcode, operand) for opcode, operand in raw] + [Instruction(OpCode.HALT)]
            with self.subTest(raw=raw), self.assertRaisesRegex(RuntimeError, 'invalid bytecode'):
                VirtualMachine(lambda value: None).run(code)
