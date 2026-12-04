"""Static type checks run before the interpreter executes a program."""

from .environment import Environment
from .errors import TypeError
from .nodes import Assign, Binary, Block, Expression, If, Let, Literal, Print, Statement, Variable, While


class TypeChecker:
    def check(self, statements: list[Statement]) -> None:
        self._check_statements(statements, Environment())

    def _check_statements(self, statements: list[Statement], scope: Environment) -> None:
        for statement in statements:
            if isinstance(statement, Let):
                value_type = self._expression_type(statement.initializer, scope)
                declared_type = statement.annotation or value_type
                if statement.annotation is not None and statement.annotation != value_type:
                    self._error(
                        statement.line,
                        statement.column,
                        f"variable '{statement.name}' is declared {statement.annotation} but initialized with {value_type}",
                    )
                if statement.name in scope.values:
                    self._error(statement.line, statement.column, f"'{statement.name}' is already defined in this scope")
                scope.define(statement.name, declared_type)
            elif isinstance(statement, Assign):
                binding = scope.find(statement.name)
                if binding is None:
                    self._error(statement.line, statement.column, f"undefined variable '{statement.name}'")
                expected = binding.values[statement.name]
                actual = self._expression_type(statement.value, scope)
                if expected != actual:
                    self._error(
                        statement.line,
                        statement.column,
                        f"cannot assign {actual} to {expected} variable '{statement.name}'",
                    )
            elif isinstance(statement, Print):
                self._expression_type(statement.value, scope)
            elif isinstance(statement, Block):
                self._check_block(statement, scope)
            elif isinstance(statement, If):
                condition_type = self._expression_type(statement.condition, scope)
                if condition_type != "bool":
                    self._error(statement.line, statement.column, "if condition must be bool")
                self._check_block(statement.then_block, scope)
                if statement.else_block is not None:
                    self._check_block(statement.else_block, scope)
            elif isinstance(statement, While):
                condition_type = self._expression_type(statement.condition, scope)
                if condition_type != "bool":
                    self._error(statement.line, statement.column, "while condition must be bool")
                self._check_block(statement.body, scope)

    def _check_block(self, block: Block, parent: Environment) -> None:
        self._check_statements(block.statements, Environment(parent))

    def _expression_type(self, expression: Expression, scope: Environment) -> str:
        if isinstance(expression, Literal):
            if type(expression.value) is bool:
                return "bool"
            if type(expression.value) is int:
                return "int"
            return "string"
        if isinstance(expression, Variable):
            binding = scope.find(expression.name)
            if binding is None:
                self._error(expression.line, expression.column, f"undefined variable '{expression.name}'")
            return binding.values[expression.name]

        left_type = self._expression_type(expression.left, scope)
        right_type = self._expression_type(expression.right, scope)
        operator = expression.operator
        if operator in {"+", "-", "*", "/"}:
            if left_type != "int" or right_type != "int":
                self._error(expression.line, expression.column, f"operator '{operator}' requires int operands")
            return "int"
        if operator in {"<", ">", "<=", ">="}:
            if left_type != "int" or right_type != "int":
                self._error(expression.line, expression.column, f"operator '{operator}' requires int operands")
            return "bool"
        if left_type != right_type:
            self._error(
                expression.line,
                expression.column,
                f"operator '{operator}' requires operands of the same type, got {left_type} and {right_type}",
            )
        return "bool"

    @staticmethod
    def _error(line: int, column: int, message: str):
        raise TypeError(message, line, column)
