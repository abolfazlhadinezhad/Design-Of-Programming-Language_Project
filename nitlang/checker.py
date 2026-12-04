"""Static type checks run before the interpreter executes a program."""

from dataclasses import dataclass
from typing import cast

from .environment import Environment
from .errors import TypeError
from .nodes import (
    Assign, Binary, Block, Call, Expression, ExpressionStatement, FunctionDeclaration,
    If, Lambda, Let, ListLiteral, Literal, Parameter, Print, Return, Statement,
    TypeAnnotation, Variable, While, MakeReference, ReferenceAssign, ConditionalExpression,
)


@dataclass(frozen=True)
class FunctionType:
    parameters: tuple["ValueType", ...]
    result: "ValueType | None"


@dataclass(frozen=True)
class ListType:
    element: "ValueType"


@dataclass(frozen=True)
class ReferenceType:
    element: "ValueType"


ValueType = str | FunctionType | ListType | ReferenceType
VOID = "void"
NEVER = "never"
MAP_BUILTIN = "map-builtin"
PRIMITIVES = {"int", "bool", "string"}


@dataclass
class ReturnContext:
    values: list[ValueType]


class TypeChecker:
    def check(self, statements: list[Statement]) -> None:
        self._check_statements(statements, Environment(), None)

    def _check_statements(
        self,
        statements: list[Statement],
        scope: Environment,
        returns: ReturnContext | None,
    ) -> None:
        for statement in statements:
            if isinstance(statement, Let):
                actual = self._expression_type(statement.initializer, scope)
                self._require_value(actual, statement.line, statement.column, "variable initializer")
                declared = self._annotation_type(statement.annotation) if statement.annotation else actual
                if not self._assignable(declared, actual):
                    self._error(
                        statement.line,
                        statement.column,
                        f"variable '{statement.name}' is declared {self._show(declared)} but initialized with {self._show(actual)}",
                    )
                self._define(scope, statement.name, declared, statement.line, statement.column)
            elif isinstance(statement, Assign):
                binding = scope.find(statement.name)
                if binding is None:
                    self._error(statement.line, statement.column, f"undefined variable '{statement.name}'")
                expected = cast(ValueType, binding.values[statement.name].value)
                actual = self._expression_type(statement.value, scope)
                self._require_value(actual, statement.line, statement.column, "assignment")
                if not self._assignable(expected, actual):
                    self._error(
                        statement.line,
                        statement.column,
                        f"cannot assign {self._show(actual)} to {self._show(expected)} variable '{statement.name}'",
                    )
            elif isinstance(statement, FunctionDeclaration):
                self._check_function(statement, scope)
            elif isinstance(statement, ReferenceAssign):
                target = self._expression_type(statement.target, scope)
                if not isinstance(target, ReferenceType):
                    self._error(statement.line, statement.column, "':=' requires a reference target")
                actual = self._expression_type(statement.value, scope)
                self._require_value(actual, statement.line, statement.column, "reference assignment")
                if not self._assignable(target.element, actual):
                    self._error(statement.line, statement.column,
                                f"reference expects {self._show(target.element)} but received {self._show(actual)}")
            elif isinstance(statement, Return):
                if returns is None:
                    self._error(statement.line, statement.column, "return is only valid inside a function")
                value_type = VOID if statement.value is None else self._expression_type(statement.value, scope)
                if value_type == MAP_BUILTIN:
                    self._error(statement.line, statement.column, "map cannot be returned as a value")
                returns.values.append(value_type)
            elif isinstance(statement, ExpressionStatement):
                self._expression_type(statement.expression, scope)
            elif isinstance(statement, Print):
                value_type = self._expression_type(statement.value, scope)
                self._require_value(value_type, statement.line, statement.column, "print")
            elif isinstance(statement, Block):
                self._check_block(statement, scope, returns)
            elif isinstance(statement, If):
                condition_type = self._expression_type(statement.condition, scope)
                if condition_type != "bool":
                    self._error(statement.line, statement.column, "if condition must be bool")
                self._check_block(statement.then_block, scope, returns)
                if statement.else_block is not None:
                    self._check_block(statement.else_block, scope, returns)
            elif isinstance(statement, While):
                condition_type = self._expression_type(statement.condition, scope)
                if condition_type != "bool":
                    self._error(statement.line, statement.column, "while condition must be bool")
                self._check_block(statement.body, scope, returns)
            else:
                self._error(statement.line, statement.column, "expected Core AST; run desugaring first")

    def _check_function(self, function: FunctionDeclaration, parent: Environment) -> None:
        parameter_types = tuple(self._annotation_type(param.annotation) for param in function.parameters)
        declared_result = (
            self._annotation_type(function.return_annotation, allow_void=True)
            if function.return_annotation is not None
            else None
        )
        signature = FunctionType(parameter_types, declared_result)
        self._define(parent, function.name, signature, function.line, function.column)

        local = Environment(parent)
        for parameter, parameter_type in zip(function.parameters, parameter_types):
            self._define(local, parameter.name, parameter_type, parameter.line, parameter.column)

        returns = ReturnContext([])
        self._check_statements(function.body.statements, local, returns)

        if declared_result is not None:
            result = declared_result
            for actual in returns.values:
                if not self._assignable(result, actual):
                    self._error(
                        function.line,
                        function.column,
                        f"function '{function.name}' returns {self._show(actual)} but declares {self._show(result)}",
                    )
        elif not returns.values:
            result = VOID
        else:
            result = returns.values[0]
            for actual in returns.values[1:]:
                result = self._join(result, actual, function.line, function.column, "return types")

        if result != VOID and not self._always_returns(function.body.statements):
            self._error(function.line, function.column, f"function '{function.name}' may finish without returning a value")
        parent.values[function.name].value = FunctionType(parameter_types, result)

    def _check_block(self, block: Block, parent: Environment, returns: ReturnContext | None) -> None:
        self._check_statements(block.statements, Environment(parent), returns)

    def _expression_type(self, expression: Expression, scope: Environment) -> ValueType:
        if isinstance(expression, ConditionalExpression):
            condition = self._expression_type(expression.condition, scope)
            if condition != "bool":
                self._error(expression.line, expression.column, "conditional expression condition must be bool")
            then_type = self._expression_type(expression.then_value, scope)
            else_type = self._expression_type(expression.else_value, scope)
            self._require_value(then_type, expression.line, expression.column, "conditional result")
            self._require_value(else_type, expression.line, expression.column, "conditional result")
            return self._join(then_type, else_type, expression.line, expression.column, "conditional branches")
        if isinstance(expression, MakeReference):
            if not isinstance(expression.target, Variable):
                self._error(expression.line, expression.column, "ref requires a variable, not a temporary value")
            target = self._expression_type(expression.target, scope)
            self._require_value(target, expression.line, expression.column, "reference target")
            return ReferenceType(target)
        if isinstance(expression, Literal):
            if type(expression.value) is bool:
                return "bool"
            if type(expression.value) is int:
                return "int"
            return "string"
        if isinstance(expression, Variable):
            if expression.name == "map":
                return MAP_BUILTIN
            binding = scope.find(expression.name)
            if binding is None:
                self._error(expression.line, expression.column, f"undefined variable '{expression.name}'")
            return cast(ValueType, binding.values[expression.name].value)
        if isinstance(expression, Lambda):
            parameter_types = tuple(self._annotation_type(param.annotation) for param in expression.parameters)
            local = Environment(scope)
            for parameter, parameter_type in zip(expression.parameters, parameter_types):
                self._define(local, parameter.name, parameter_type, parameter.line, parameter.column)
            result = self._expression_type(expression.body, local)
            self._require_value(result, expression.line, expression.column, "lambda result")
            return FunctionType(parameter_types, result)
        if isinstance(expression, ListLiteral):
            if not expression.elements:
                return ListType(NEVER)
            element_type = self._expression_type(expression.elements[0], scope)
            self._require_value(element_type, expression.line, expression.column, "list element")
            for element in expression.elements[1:]:
                next_type = self._expression_type(element, scope)
                self._require_value(next_type, element.line, element.column, "list element")
                element_type = self._join(element_type, next_type, element.line, element.column)
            return ListType(element_type)
        if isinstance(expression, Call):
            return self._call_type(expression, scope)

        if not isinstance(expression, Binary):
            self._error(expression.line, expression.column, "expected Core AST; run desugaring first")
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
        if left_type not in PRIMITIVES or left_type != right_type:
            self._error(
                expression.line,
                expression.column,
                f"operator '{operator}' requires matching primitive operands, got {self._show(left_type)} and {self._show(right_type)}",
            )
        return "bool"

    def _call_type(self, call: Call, scope: Environment) -> ValueType:
        if isinstance(call.callee, Variable) and call.callee.name == "map":
            if len(call.arguments) != 2:
                self._error(call.line, call.column, "map expects a function and a list")
            function_type = self._expression_type(call.arguments[0], scope)
            list_type = self._expression_type(call.arguments[1], scope)
            if not isinstance(function_type, FunctionType) or len(function_type.parameters) != 1:
                self._error(call.line, call.column, "map's first argument must be a one-parameter function")
            if not isinstance(list_type, ListType):
                self._error(call.line, call.column, "map's second argument must be a list")
            if function_type.result is None or function_type.result == VOID:
                self._error(call.line, call.column, "map's function must return a value")
            if list_type.element != NEVER and not self._assignable(function_type.parameters[0], list_type.element):
                self._error(
                    call.line,
                    call.column,
                    f"map function expects {self._show(function_type.parameters[0])} items but list contains {self._show(list_type.element)}",
                )
            return ListType(function_type.result)

        callee_type = self._expression_type(call.callee, scope)
        if not isinstance(callee_type, FunctionType):
            self._error(call.line, call.column, f"{self._show(callee_type)} is not callable")
        if callee_type.result is None:
            self._error(call.line, call.column, "recursive functions without a return annotation need an explicit result type")
        if len(call.arguments) != len(callee_type.parameters):
            self._error(
                call.line,
                call.column,
                f"function expects {len(callee_type.parameters)} arguments but received {len(call.arguments)}",
            )
        for index, (argument, expected) in enumerate(zip(call.arguments, callee_type.parameters), 1):
            actual = self._expression_type(argument, scope)
            self._require_value(actual, argument.line, argument.column, f"argument {index}")
            if not self._assignable(expected, actual):
                self._error(
                    argument.line,
                    argument.column,
                    f"argument {index} expects {self._show(expected)} but received {self._show(actual)}",
                )
        return callee_type.result

    def _annotation_type(self, annotation: TypeAnnotation, allow_void: bool = False) -> ValueType:
        if annotation.name == "ref" and annotation.element is not None:
            return ReferenceType(self._annotation_type(annotation.element))
        if annotation.name in PRIMITIVES or (allow_void and annotation.name == VOID):
            if annotation.parameters or annotation.element is not None or annotation.result is not None:
                self._error(1, 1, "malformed primitive type annotation")
            return annotation.name
        if annotation.name == "list" and annotation.element is not None:
            element = self._annotation_type(annotation.element)
            return ListType(element)
        if annotation.name == "fn" and annotation.result is not None:
            parameters = tuple(self._annotation_type(param) for param in annotation.parameters)
            result = self._annotation_type(annotation.result, allow_void=True)
            return FunctionType(parameters, result)
        self._error(1, 1, f"invalid type annotation '{annotation.name}'")

    def _assignable(self, expected: ValueType, actual: ValueType) -> bool:
        if expected == actual:
            return True
        if isinstance(expected, ListType) and isinstance(actual, ListType):
            return actual.element == NEVER or self._assignable(expected.element, actual.element)
        return False

    def _join(
        self,
        left: ValueType,
        right: ValueType,
        line: int,
        column: int,
        context: str = "list elements",
    ) -> ValueType:
        if left == right:
            return left
        if isinstance(left, ListType) and isinstance(right, ListType):
            if left.element == NEVER:
                return right
            if right.element == NEVER:
                return left
            return ListType(self._join(left.element, right.element, line, column, context))
        self._error(line, column, f"{context} must have one type, got {self._show(left)} and {self._show(right)}")

    def _require_value(self, value_type: ValueType, line: int, column: int, context: str) -> None:
        if value_type in {VOID, MAP_BUILTIN}:
            self._error(line, column, f"{context} must have a value")

    def _define(self, scope: Environment, name: str, value: ValueType, line: int, column: int) -> None:
        if name in scope.values:
            self._error(line, column, f"'{name}' is already defined in this scope")
        scope.define(name, value)

    def _always_returns(self, statements: list[Statement]) -> bool:
        for statement in statements:
            if isinstance(statement, Return):
                return True
            if isinstance(statement, Block) and self._always_returns(statement.statements):
                return True
            if isinstance(statement, If) and statement.else_block is not None:
                if self._always_returns(statement.then_block.statements) and self._always_returns(statement.else_block.statements):
                    return True
        return False

    @staticmethod
    def _show(value_type: ValueType) -> str:
        if isinstance(value_type, ReferenceType):
            return f"ref[{TypeChecker._show(value_type.element)}]"
        if isinstance(value_type, ListType):
            return f"list[{TypeChecker._show(value_type.element)}]"
        if isinstance(value_type, FunctionType):
            parameters = ", ".join(TypeChecker._show(param) for param in value_type.parameters)
            result = "<inferred>" if value_type.result is None else TypeChecker._show(value_type.result)
            return f"fn({parameters}) -> {result}"
        return value_type

    @staticmethod
    def _error(line: int, column: int, message: str):
        raise TypeError(message, line, column)
