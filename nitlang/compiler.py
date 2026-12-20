"""Compile a type-checked core AST to bytecode; never execute source nodes."""

from dataclasses import replace

from .bytecode import BINARY_OPS, Instruction, OpCode
from .errors import UnsupportedFeature
from .nodes import (
    Assign, Binary, Block, ConditionalExpression, Expression, If, Let, Literal,
    Print, Statement, Variable, While,
)


class Compiler:
    def compile(self, statements: list[Statement]) -> list[Instruction]:
        self.instructions: list[Instruction] = []
        for statement in statements:
            self._statement(statement)
        self._emit(OpCode.HALT)
        return self.instructions

    def _emit(self, opcode: OpCode, operand=None, node=None) -> int:
        address = len(self.instructions)
        self.instructions.append(
            Instruction(
                opcode,
                operand,
                node.line if node is not None else None,
                node.column if node is not None else None,
            )
        )
        return address

    def _patch(self, address: int) -> None:
        # A jump target becomes known after its block has been emitted.
        self.instructions[address] = replace(
            self.instructions[address],
            operand=len(self.instructions),
        )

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

        elif isinstance(statement, If):
            self._expression(statement.condition)
            false_jump = self._emit(OpCode.JUMP_IF_FALSE, node=statement)
            self._statement(statement.then_block)
            if statement.else_block is not None:
                end_jump = self._emit(OpCode.JUMP, node=statement)
                self._patch(false_jump)
                self._statement(statement.else_block)
                self._patch(end_jump)
            else:
                self._patch(false_jump)

        elif isinstance(statement, While):
            condition_start = len(self.instructions)
            self._expression(statement.condition)
            exit_jump = self._emit(OpCode.JUMP_IF_FALSE, node=statement)
            self._statement(statement.body)
            self._emit(OpCode.JUMP, condition_start, statement)
            self._patch(exit_jump)
        else:
            self._unsupported(statement)

    def _expression(self, expression: Expression) -> None:
        if isinstance(expression, Literal):
            if type(expression.value) not in {int, bool, str}:
                self._unsupported(expression)
            self._emit(
                OpCode.PUSH_CONST,
                expression.value,
                expression,
            )

        elif isinstance(expression, Variable):
            self._emit(OpCode.LOAD, expression.name, expression)

        elif isinstance(expression, Binary) and expression.operator in BINARY_OPS:
            self._expression(expression.left)
            self._expression(expression.right)
            self._emit(BINARY_OPS[expression.operator], node=expression)

        elif isinstance(expression, ConditionalExpression):
            self._expression(expression.condition)
            false_jump = self._emit(OpCode.JUMP_IF_FALSE, node=expression)
            self._expression(expression.then_value)
            end_jump = self._emit(OpCode.JUMP, node=expression)
            self._patch(false_jump)
            self._expression(expression.else_value)
            self._patch(end_jump)
        else:
            self._unsupported(expression)

    @staticmethod
    def _unsupported(node) -> None:
        labels = {
            "FunctionDeclaration": "function declarations", "Lambda": "lambda expressions",
            "Call": "function/method calls (including map)", "ExpressionStatement": "call statements",
            "ListLiteral": "list literals", "MakeReference": "references",
            "ReferenceAssign": "reference mutation", "ClassDeclaration": "class declarations",
            "Member": "object members", "FieldAssign": "field assignments",
            "NewObject": "object construction", "Throw": "throw", "TryCatch": "try/catch",
            "Return": "return", "For": "surface for nodes (desugar first)",
            "Match": "match expressions",
            "Lazy": "lazy expressions", "Force": "force expressions",
            "And": "surface and nodes (desugar first)",
        }
        name = type(node).__name__
        raise UnsupportedFeature(
            f"VM backend does not support {labels.get(name, name)}",
            node.line,
            node.column,
        )
