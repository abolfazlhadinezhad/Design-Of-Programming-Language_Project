"""Tree-walk interpreter for type-checked NITLang core programs."""

from collections.abc import Callable
from dataclasses import dataclass

from .environment import Environment
from .errors import RuntimeError
from .memory import Cell, Reference
from .nodes import (
    Assign, Binary, Block, Call, Expression, ExpressionStatement,
    FunctionDeclaration, If, Lambda, Let, ListLiteral, Literal, Parameter,
    Print, Return, Statement, Variable, While, MakeReference, ReferenceAssign, ConditionalExpression,
    ClassDeclaration, FieldAssign, Member, NewObject,
    Throw, TryCatch, Match, Lazy, Force,
)


@dataclass
class FunctionValue:
    parameters: list[Parameter]
    body: Block | Expression
    closure: Environment


@dataclass(eq=False)
class LazyValue:
    expression: Expression
    closure: Environment
    value: object = None
    ready: bool = False
    evaluating: bool = False


@dataclass(eq=False)
class ClassValue:
    name: str
    fields: list[str]
    methods: dict[str, FunctionValue]


@dataclass(eq=False)
class Instance:
    klass: ClassValue
    fields: dict[str, Cell]


_UNINITIALIZED = object()


class _BuiltinMap:
    pass


_MAP = _BuiltinMap()


class _ReturnSignal(Exception):
    def __init__(self, value: object):
        self.value = value


class _ThrownSignal(Exception):
    def __init__(self, payload: str, line: int, column: int):
        self.payload = payload
        self.line = line
        self.column = column


class Interpreter:
    def __init__(self, output: Callable[[str], None] | None = None):
        self.output = output or print

    def run(self, statements: list[Statement]) -> None:
        self.classes: dict[str, ClassValue] = {}
        scope = Environment()
        try:
            for statement in statements:
                self._execute(statement, scope)
        except RecursionError:
            raise RuntimeError("maximum call depth exceeded") from None
        except _ThrownSignal as thrown:
            raise RuntimeError(
                f"uncaught exception: {thrown.payload}",
                thrown.line,
                thrown.column,
            ) from None

    def _execute(self, statement: Statement, scope: Environment) -> None:
        if isinstance(statement, Throw):
            payload = self._evaluate(statement.value, scope)
            if not isinstance(payload, str):
                raise RuntimeError(
                    "throw payload must be string",
                    statement.line,
                    statement.column,
                )
            raise _ThrownSignal(payload, statement.line, statement.column)

        elif isinstance(statement, TryCatch):
            try:
                self._execute_block(statement.body, scope)
            except _ThrownSignal as thrown:
                handler = Environment(scope)
                handler.define(statement.name, thrown.payload)
                for child in statement.handler.statements:
                    self._execute(child, handler)

        elif isinstance(statement, ClassDeclaration):
            parent = self.classes.get(statement.parent) if statement.parent is not None else None
            if statement.parent is not None and parent is None:
                raise RuntimeError(
                    "parent class has not been declared",
                    statement.line,
                    statement.column,
                )
            fields = list(parent.fields) if parent is not None else []
            methods = dict(parent.methods) if parent is not None else {}
            fields.extend(f.name for f in statement.fields)
            methods.update({method.name: FunctionValue(method.parameters, method.body, scope.capture())
                            for method in statement.methods})
            self.classes[statement.name] = ClassValue(statement.name, fields, methods)

        elif isinstance(statement, FieldAssign):
            receiver = self._instance(
                self._evaluate(statement.target.receiver, scope),
                statement.line,
                statement.column,
            )
            if statement.target.name not in receiver.fields:
                raise RuntimeError(
                    f"unknown field '{statement.target.name}'",
                    statement.line,
                    statement.column,
                )
            receiver.fields[statement.target.name].value = self._evaluate(statement.value, scope)

        elif isinstance(statement, Let):
            scope.define(statement.name, self._evaluate(statement.initializer, scope))

        elif isinstance(statement, Assign):
            value = self._evaluate(statement.value, scope)
            if not scope.assign(statement.name, value):
                raise RuntimeError(
                    f"undefined variable '{statement.name}'",
                    statement.line,
                    statement.column,
                )

        elif isinstance(statement, FunctionDeclaration):
            function = FunctionValue(
                statement.parameters,
                statement.body,
                scope,
            )
            scope.define(statement.name, function)
            # Include the function's own binding so recursive calls can find it.
            function.closure = scope.capture()

        elif isinstance(statement, ReferenceAssign):
            target = self._evaluate(statement.target, scope)
            if not isinstance(target, Reference):
                raise RuntimeError(
                    "':=' requires a reference target",
                    statement.line,
                    statement.column,
                )
            target.target.value = self._evaluate(statement.value, scope)

        elif isinstance(statement, Return):
            value = None if statement.value is None else self._evaluate(statement.value, scope)
            raise _ReturnSignal(value)

        elif isinstance(statement, ExpressionStatement):
            self._evaluate(statement.expression, scope)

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
        else:
            raise RuntimeError(
                "expected Core AST; run desugaring first",
                statement.line,
                statement.column,
            )

    def _execute_block(self, block: Block, parent: Environment) -> None:
        scope = Environment(parent)
        for statement in block.statements:
            self._execute(statement, scope)

    def _evaluate(self, expression: Expression, scope: Environment) -> object:
        if isinstance(expression, Lazy):
            return LazyValue(expression.value, scope.capture())

        if isinstance(expression, Force):
            deferred = self._evaluate(expression.value, scope)
            if not isinstance(deferred, LazyValue):
                raise RuntimeError(
                    "force requires a lazy value",
                    expression.line,
                    expression.column,
                )

            if deferred.evaluating:
                raise RuntimeError(
                    "cyclic lazy evaluation",
                    expression.line,
                    expression.column,
                )

            if not deferred.ready:
                deferred.evaluating = True
                try:
                    # Cache only successful evaluations; a thrown value can be retried.
                    deferred.value = self._evaluate(deferred.expression, deferred.closure)
                    deferred.ready = True
                finally:
                    deferred.evaluating = False
            return deferred.value

        if isinstance(expression, Match):
            # Keep the subject value once, even if its expression has side effects.
            subject = self._evaluate(expression.subject, scope)
            if type(subject) not in {int, bool, str}:
                raise RuntimeError(
                    "match subject must be int, bool, or string",
                    expression.line,
                    expression.column,
                )
            for arm in expression.arms:
                if arm.pattern is None or (type(subject) is type(arm.pattern.value) and subject == arm.pattern.value):
                    return self._evaluate(arm.body, scope)
            raise RuntimeError(
                "non-exhaustive match expression",
                expression.line,
                expression.column,
            )

        if isinstance(expression, NewObject):
            klass = self.classes.get(expression.name)
            if klass is None:
                raise RuntimeError(
                    f"unknown class '{expression.name}'",
                    expression.line,
                    expression.column,
                )
            arguments = [self._evaluate(arg, scope) for arg in expression.arguments]
            instance = Instance(klass, {name: Cell(_UNINITIALIZED) for name in klass.fields})
            if "init" in klass.methods:
                self._call(
                    self._bind(klass.methods["init"], instance),
                    arguments,
                    expression.line,
                    expression.column,
                )

            elif arguments:
                raise RuntimeError(
                    "default initializer expects no arguments",
                    expression.line,
                    expression.column,
                )
            return instance

        if isinstance(expression, Member):
            receiver = self._instance(
                self._evaluate(expression.receiver, scope),
                expression.line,
                expression.column,
            )
            if expression.name in receiver.fields:
                value = receiver.fields[expression.name].value
                if value is _UNINITIALIZED:
                    raise RuntimeError(
                        f"field '{expression.name}' is uninitialized",
                        expression.line,
                        expression.column,
                    )
                return value

            if expression.name != "init" and expression.name in receiver.klass.methods:
                return self._bind(
                    receiver.klass.methods[expression.name],
                    receiver,
                )
            raise RuntimeError(
                f"unknown or inaccessible member '{expression.name}'",
                expression.line,
                expression.column,
            )

        if isinstance(expression, ConditionalExpression):
            branch = expression.then_value if self._evaluate(expression.condition, scope) else expression.else_value
            return self._evaluate(branch, scope)

        if isinstance(expression, MakeReference):
            if not isinstance(expression.target, Variable):
                raise RuntimeError(
                    "ref requires a variable",
                    expression.line,
                    expression.column,
                )
            binding = scope.find(expression.target.name)
            if binding is None:
                raise RuntimeError(
                    f"undefined variable '{expression.target.name}'",
                    expression.line,
                    expression.column,
                )
            return Reference(binding.values[expression.target.name])

        if isinstance(expression, Literal):
            return expression.value

        if isinstance(expression, Variable):
            if expression.name == "map":
                return _MAP
            binding = scope.find(expression.name)
            if binding is None:
                raise RuntimeError(
                    f"undefined variable '{expression.name}'",
                    expression.line,
                    expression.column,
                )
            return binding.values[expression.name].value

        if isinstance(expression, Lambda):
            return FunctionValue(
                expression.parameters,
                expression.body,
                scope.capture(),
            )

        if isinstance(expression, ListLiteral):
            return [self._evaluate(element, scope) for element in expression.elements]

        if isinstance(expression, Call):
            callee = self._evaluate(expression.callee, scope)
            arguments = [self._evaluate(argument, scope) for argument in expression.arguments]
            return self._call(
                callee,
                arguments,
                expression.line,
                expression.column,
            )

        if not isinstance(expression, Binary):
            raise RuntimeError(
                "expected Core AST; run desugaring first",
                expression.line,
                expression.column,
            )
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
                raise RuntimeError(
                    "division by zero",
                    expression.line,
                    expression.column,
                )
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
        raise RuntimeError(
            f"unsupported operator '{operator}'",
            expression.line,
            expression.column,
        )

    @staticmethod
    def _instance(value: object, line: int, column: int) -> Instance:
        if not isinstance(value, Instance):
            raise RuntimeError(
                "member access requires an object",
                line,
                column,
            )
        return value

    @staticmethod
    def _bind(method: FunctionValue, instance: Instance) -> FunctionValue:
        local = Environment(method.closure)
        local.define("this", instance)
        return FunctionValue(method.parameters, method.body, local)

    def _call(self, callee: object, arguments: list[object], line: int, column: int) -> object:
        if callee is _MAP:
            if len(arguments) != 2:
                raise RuntimeError(
                    "map expects a function and a list",
                    line,
                    column,
                )
            function, values = arguments
            if not isinstance(values, list):
                raise RuntimeError(
                    "map's second argument must be a list",
                    line,
                    column,
                )
            return [self._call(function, [value], line, column) for value in values]

        if not isinstance(callee, FunctionValue):
            raise RuntimeError(
                "attempted to call a non-function value",
                line,
                column,
            )

        if len(arguments) != len(callee.parameters):
            raise RuntimeError(
                f"function expects {len(callee.parameters)} arguments but received {len(arguments)}",
                line,
                column,
            )
        local = Environment(callee.closure)
        for parameter, value in zip(callee.parameters, arguments):
            local.define(parameter.name, value)
        if isinstance(callee.body, Block):
            try:
                for statement in callee.body.statements:
                    self._execute(statement, local)
            except _ReturnSignal as returned:
                return returned.value
            return None
        return self._evaluate(callee.body, local)

    @staticmethod
    def _format(value: object) -> str:
        if isinstance(value, LazyValue):
            return "<lazy>"

        if isinstance(value, Instance):
            return f"<{value.klass.name} object>"

        if isinstance(value, Reference):
            return "<reference>"

        if type(value) is bool:
            return "true" if value else "false"

        if isinstance(value, list):
            return "[" + ", ".join(Interpreter._format(item) for item in value) + "]"

        if isinstance(value, FunctionValue):
            return "<function>"

        if value is _MAP:
            return "<builtin map>"

        if value is None:
            return "()"
        return str(value)
