"""Compile a type-checked core AST to bytecode; never execute source nodes."""

from .bytecode import BINARY_OPS, Instruction, OpCode
from .errors import UnsupportedFeature
from .nodes import Assign, Binary, Block, Expression, Let, Literal, Print, Statement, Variable


class Compiler:
    def compile(self, statements: list[Statement]) -> list[Instruction]:
        self.instructions: list[Instruction] = []
        for statement in statements:
            self._statement(statement)
        self._emit(OpCode.HALT)
        return self.instructions

    def _emit(self, opcode: OpCode, operand=None, node=None) -> int:
        address = len(self.instructions)
        self.instructions.append(Instruction(opcode, operand,
                                             node.line if node is not None else None,
                                             node.column if node is not None else None))
        return address

    def _statement(self, statement: Statement) -> None:
        if isinstance(statement, Let):
            self._expression(statement.initializer)
            self._emit(OpCode.DEFINE, statement.name, statement)
        elif isinstance(statement, Assign):
            self._expression(statement.value)
            self._emit(OpCode.STORE, statement.name, statement)
        elif isinstance(statement, Print):
            self._expression(statement.value)
            self._emit(OpCode.PRINT, node=statement)
        elif isinstance(statement, Block):
            self._emit(OpCode.ENTER_SCOPE, node=statement)
            for child in statement.statements:
                self._statement(child)
            self._emit(OpCode.EXIT_SCOPE, node=statement)
        else:
            self._unsupported(statement)

    def _expression(self, expression: Expression) -> None:
        if isinstance(expression, Literal):
            if type(expression.value) not in {int, bool, str}:
                self._unsupported(expression)
            self._emit(OpCode.PUSH_CONST, expression.value, expression)
        elif isinstance(expression, Variable):
            self._emit(OpCode.LOAD, expression.name, expression)
        elif isinstance(expression, Binary) and expression.operator in BINARY_OPS:
            self._expression(expression.left)
            self._expression(expression.right)
            self._emit(BINARY_OPS[expression.operator], node=expression)
        else:
            self._unsupported(expression)

    @staticmethod
    def _unsupported(node) -> None:
        raise UnsupportedFeature(f"VM backend does not support {type(node).__name__}", node.line, node.column)
