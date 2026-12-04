import unittest

from nitlang.bytecode import Instruction, OpCode, disassemble


class BytecodeTests(unittest.TestCase):
    def test_listing_preserves_addresses_and_operand_types(self):
        code = [Instruction(OpCode.PUSH_CONST, 2), Instruction(OpCode.DEFINE, 'x'),
                Instruction(OpCode.PUSH_CONST, True), Instruction(OpCode.PRINT), Instruction(OpCode.HALT)]
        self.assertEqual(disassemble(code),
                         "0000 PUSH_CONST 2\n0001 DEFINE 'x'\n0002 PUSH_CONST True\n0003 PRINT\n0004 HALT")

    def test_string_operands_are_escaped_on_one_listing_line(self):
        self.assertEqual(disassemble([Instruction(OpCode.PUSH_CONST, 'a\nb')]), "0000 PUSH_CONST 'a\\nb'")
