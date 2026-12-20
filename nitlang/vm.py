"""A stack-based bytecode VM independent of the AST and tree-walk interpreter."""

from collections.abc import Callable

from .bytecode import BINARY_OPS, Instruction, OpCode
from .errors import RuntimeError


Scalar = int | bool | str
Trace = Callable[[int, Instruction, tuple[Scalar, ...]], None]


class VirtualMachine:
    def __init__(self, output: Callable[[str], None] | None = None, trace: Trace | None = None):
        self.output = output or print
        self.trace = trace

    def run(self, instructions: list[Instruction]) -> None:
        self._validate(instructions)
        self.instructions = list(instructions)
        self.pc = 0
        self.stack: list[Scalar] = []
        self.scopes: list[dict[str, Scalar]] = [{}]

        while True:
            if not 0 <= self.pc < len(self.instructions):
                self._invalid("program counter is outside the instruction list")
            instruction = self.instructions[self.pc]
            if self.trace is not None:
                self.trace(self.pc, instruction, tuple(self.stack))
            # Jumps can override the next sequential instruction.
            self.pc += 1
            opcode, operand = instruction.opcode, instruction.operand

            if opcode == OpCode.PUSH_CONST:
                self.stack.append(operand)

            elif opcode == OpCode.LOAD:
                binding = self._find(operand)
                if binding is None:
                    self._invalid(f"LOAD of undefined variable '{operand}'", instruction)
                self.stack.append(binding[operand])

            elif opcode == OpCode.DEFINE:
                if operand in self.scopes[-1]:
                    self._invalid(f"duplicate definition '{operand}'", instruction)
                self.scopes[-1][operand] = self._pop(instruction)

            elif opcode == OpCode.STORE:
                binding = self._find(operand)
                if binding is None:
                    self._invalid(f"STORE to undefined variable '{operand}'", instruction)
                value = self._pop(instruction)
                if type(value) is not type(binding[operand]):
                    self._invalid("STORE changes a variable's type", instruction)
                binding[operand] = value

            elif opcode in BINARY_OPS.values():
                self._binary(instruction)

            elif opcode == OpCode.JUMP:
                self.pc = operand

            elif opcode == OpCode.JUMP_IF_FALSE:
                condition = self._pop(instruction)
                if type(condition) is not bool:
                    self._invalid("JUMP_IF_FALSE requires bool", instruction)

                if not condition:
                    self.pc = operand

            elif opcode == OpCode.PRINT:
                value = self._pop(instruction)
                self.output(str(value).lower() if type(value) is bool else str(value))

            elif opcode == OpCode.ENTER_SCOPE:
                self.scopes.append({})

            elif opcode == OpCode.EXIT_SCOPE:
                if len(self.scopes) == 1:
                    self._invalid("cannot exit the global scope", instruction)
                self.scopes.pop()

            elif opcode == OpCode.HALT:
                if self.stack or len(self.scopes) != 1:
                    self._invalid("HALT requires an empty stack and balanced scopes", instruction)
                return


    def _find(self, name: str) -> dict[str, Scalar] | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope
        return None

    def _pop(self, instruction: Instruction) -> Scalar:
        if not self.stack:
            self._invalid("operand stack underflow", instruction)
        return self.stack.pop()

    def _binary(self, instruction: Instruction) -> None:
        if len(self.stack) < 2:
            self._invalid("binary operation needs two operands", instruction)
        right, left = self.stack.pop(), self.stack.pop()
        opcode = instruction.opcode
        if opcode in {OpCode.EQ, OpCode.NE}:
            if type(left) is not type(right):
                self._invalid("equality requires matching primitive types", instruction)
            result = left == right if opcode == OpCode.EQ else left != right
        else:
            if type(left) is not int or type(right) is not int:
                self._invalid(f"{opcode.value} requires int operands", instruction)

            if opcode == OpCode.ADD:
                result = left + right

            elif opcode == OpCode.SUB:
                result = left - right

            elif opcode == OpCode.MUL:
                result = left * right

            elif opcode == OpCode.DIV:
                if right == 0:
                    raise RuntimeError(
                        "division by zero",
                        instruction.line,
                        instruction.column,
                    )
                quotient = abs(left) // abs(right)
                result = -quotient if (left < 0) != (right < 0) else quotient

            elif opcode == OpCode.LT:
                result = left < right

            elif opcode == OpCode.GT:
                result = left > right

            elif opcode == OpCode.LE:
                result = left <= right
            else:  # GE; the instruction set is validated before execution.
                result = left >= right
        self.stack.append(result)

    def _validate(self, instructions: list[Instruction]) -> None:
        if not isinstance(instructions, list) or not instructions:
            self._invalid("expected a nonempty instruction list ending in HALT")
        for instruction in instructions:
            if not isinstance(instruction, Instruction):
                self._invalid("instruction is not an Instruction record")

            if not isinstance(instruction.opcode, OpCode):
                self._invalid(f"unknown opcode {instruction.opcode!r}", instruction)
            opcode, operand = instruction.opcode, instruction.operand
            if opcode == OpCode.PUSH_CONST:
                if type(operand) not in {int, bool, str}:
                    self._invalid("PUSH_CONST requires int, bool, or string", instruction)

            elif opcode in {OpCode.LOAD, OpCode.DEFINE, OpCode.STORE}:
                if type(operand) is not str or not operand:
                    self._invalid(f"{opcode.value} requires a nonempty variable name", instruction)

            elif opcode in {OpCode.JUMP, OpCode.JUMP_IF_FALSE}:
                if type(operand) is not int or not 0 <= operand < len(instructions):
                    self._invalid("jump target must be an instruction address", instruction)

            elif operand is not None:
                self._invalid(f"{opcode.value} does not take an operand", instruction)
        if instructions[-1].opcode != OpCode.HALT:
            self._invalid("instruction list must end in HALT")

    @staticmethod
    def _invalid(message: str, instruction: Instruction | None = None) -> None:
        raise RuntimeError(
            f"invalid bytecode: {message}",
            instruction.line if instruction is not None else None,
            instruction.column if instruction is not None else None,
        )
