"""Tree-walk interpreter for type-checked Phase 01 NITLang programs."""

from collections.abc import Callable

from .environment import Environment
from .errors import RuntimeError
from .nodes import Assign, Binary, Block, Expression, If, Let, Literal, Print, Statement, Variable, While


class Interpreter:
    def __init__(self, output: Callable[[str], None] | None = None):
        self.output = output or print

    def run(self, statements: list[Statement]) -> None:
        scope = Environment()
        for statement in statements:
            self._execute(statement, scope)

    def _execute(self, statement: Statement, scope: Environment) -> None:
        if isinstance(statement, Let):
            scope.define(statement.name, self._evaluate(statement.initializer, scope))
        elif isinstance(statement, Assign):
            value = self._evaluate(statement.value, scope)
            if not scope.assign(statement.name, value):
                raise RuntimeError(f"undefined variable '{statement.name}'", statement.line, statement.column)
        elif isinstance(statement, Print):
            self.output(self._format(self._evaluate(statement.value, scope)))
        elif isinstance(statement, Block):
            self._execute_block(statement, scope)
        elif isinstance(statement, If):
            if self._evaluate(statement.condition, scope):
                self._execute_block(statement.then_block, scope)
            elif statement.else_block is not None:
                self._execute_block(statement.else_block, scope)
        elif isinstance(statement, While):
            while self._evaluate(statement.condition, scope):
                self._execute_block(statement.body, scope)

    def _execute_block(self, block: Block, parent: Environment) -> None:
        scope = Environment(parent)
        for statement in block.statements:
            self._execute(statement, scope)

    def _evaluate(self, expression: Expression, scope: Environment) -> int | bool | str:
        if isinstance(expression, Literal):
            return expression.value
        if isinstance(expression, Variable):
            binding = scope.find(expression.name)
            if binding is None:
                raise RuntimeError(f"undefined variable '{expression.name}'", expression.line, expression.column)
            return binding.values[expression.name]

        left = self._evaluate(expression.left, scope)
        right = self._evaluate(expression.right, scope)
        operator = expression.operator
        if operator == "+":
            return left + right
        if operator == "-":
            return left - right
        if operator == "*":
            return left * right
        if operator == "/":
            if right == 0:
                raise RuntimeError("division by zero", expression.line, expression.column)
            quotient = abs(left) // abs(right)
            return -quotient if (left < 0) != (right < 0) else quotient
        if operator == "==":
            return type(left) is type(right) and left == right
        if operator == "!=":
            return type(left) is not type(right) or left != right
        if operator == "<":
            return left < right
        if operator == ">":
            return left > right
        if operator == "<=":
            return left <= right
        if operator == ">=":
            return left >= right
        raise RuntimeError(f"unsupported operator '{operator}'", expression.line, expression.column)

    @staticmethod
    def _format(value: int | bool | str) -> str:
        if type(value) is bool:
            return "true" if value else "false"
        return str(value)
