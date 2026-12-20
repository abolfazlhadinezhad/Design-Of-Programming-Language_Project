"""Static type checks run before the interpreter executes a program."""

from dataclasses import dataclass, field
from typing import cast

from .environment import Environment
from .errors import TypeError
from .nodes import (
    Assign, Binary, Block, Call, Expression, ExpressionStatement, FunctionDeclaration,
    If, Lambda, Let, ListLiteral, Literal, Parameter, Print, Return, Statement,
    TypeAnnotation, Variable, While, MakeReference, ReferenceAssign, ConditionalExpression,
    ClassDeclaration, FieldDeclaration, FieldAssign, Member, NewObject,
    Throw, TryCatch, Match, Lazy, Force,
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


@dataclass(frozen=True)
class LazyType:
    element: "ValueType"


@dataclass(eq=False)
class ClassType:
    name: str
    fields: dict[str, "ValueType"] = field(default_factory=dict)
    methods: dict[str, FunctionType] = field(default_factory=dict)
    parent: "ClassType | None" = None


ValueType = str | FunctionType | ListType | ReferenceType | LazyType | ClassType
VOID = "void"
NEVER = "never"
MAP_BUILTIN = "map-builtin"
PRIMITIVES = {"int", "bool", "string"}


@dataclass
class ReturnContext:
    values: list[ValueType]


class TypeChecker:
    def check(self, statements: list[Statement]) -> None:
        self.classes: dict[str, ClassType] = {}
        self.global_scope = Environment()
        self._check_statements(
            statements,
            self.global_scope,
            None,
        )

    def _check_statements(
        self,
        statements: list[Statement],
        scope: Environment,
        returns: ReturnContext | None,
    ) -> None:
        for statement in statements:
            if isinstance(statement, Throw):
                payload = self._expression_type(statement.value, scope)
                if payload != "string":
                    self._error(
                        statement.line,
                        statement.column,
                        "throw payload must be string",
                    )

            elif isinstance(statement, TryCatch):
                self._check_block(statement.body, scope, returns)
                handler = Environment(scope)
                handler.define(statement.name, "string")
                self._check_statements(
                    statement.handler.statements,
                    handler,
                    returns,
                )

            elif isinstance(statement, ClassDeclaration):
                self._check_class(statement, scope)

            elif isinstance(statement, FieldAssign):
                expected = self._member_type(
                    statement.target,
                    scope,
                    field_only=True,
                )
                actual = self._expression_type(statement.value, scope)
                self._require_value(
                    actual,
                    statement.line,
                    statement.column,
                    "field assignment",
                )
                if not self._assignable(expected, actual):
                    self._error(
                        statement.line,
                        statement.column,
                        "field assignment has incompatible type",
                    )

            elif isinstance(statement, Let):
                actual = self._expression_type(statement.initializer, scope)
                self._require_value(
                    actual,
                    statement.line,
                    statement.column,
                    "variable initializer",
                )
                declared = self._annotation_type(statement.annotation) if statement.annotation else actual
                if not self._assignable(declared, actual):
                    self._error(
                        statement.line,
                        statement.column,
                        f"variable '{statement.name}' is declared {self._show(declared)} but initialized with {self._show(actual)}",
                    )
                self._define(
                    scope,
                    statement.name,
                    declared,
                    statement.line,
                    statement.column,
                )

            elif isinstance(statement, Assign):
                binding = scope.find(statement.name)
                if binding is None:
                    self._error(
                        statement.line,
                        statement.column,
                        f"undefined variable '{statement.name}'",
                    )
                expected = cast(ValueType, binding.values[statement.name].value)
                actual = self._expression_type(statement.value, scope)
                self._require_value(
                    actual,
                    statement.line,
                    statement.column,
                    "assignment",
                )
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
                    self._error(
                        statement.line,
                        statement.column,
                        "':=' requires a reference target",
                    )
                actual = self._expression_type(statement.value, scope)
                self._require_value(
                    actual,
                    statement.line,
                    statement.column,
                    "reference assignment",
                )
                if not self._assignable(target.element, actual):
                    self._error(
                        statement.line,
                        statement.column,
                        f"reference expects {self._show(target.element)} but received {self._show(actual)}",
                    )

            elif isinstance(statement, Return):
                if returns is None:
                    self._error(
                        statement.line,
                        statement.column,
                        "return is only valid inside a function",
                    )
                value_type = VOID if statement.value is None else self._expression_type(statement.value, scope)
                if value_type == MAP_BUILTIN:
                    self._error(
                        statement.line,
                        statement.column,
                        "map cannot be returned as a value",
                    )
                returns.values.append(value_type)

            elif isinstance(statement, ExpressionStatement):
                self._expression_type(statement.expression, scope)

            elif isinstance(statement, Print):
                value_type = self._expression_type(statement.value, scope)
                self._require_value(
                    value_type,
                    statement.line,
                    statement.column,
                    "print",
                )

            elif isinstance(statement, Block):
                self._check_block(statement, scope, returns)

            elif isinstance(statement, If):
                condition_type = self._expression_type(statement.condition, scope)
                if condition_type != "bool":
                    self._error(
                        statement.line,
                        statement.column,
                        "if condition must be bool",
                    )
                self._check_block(
                    statement.then_block,
                    scope,
                    returns,
                )
                if statement.else_block is not None:
                    self._check_block(
                        statement.else_block,
                        scope,
                        returns,
                    )

            elif isinstance(statement, While):
                condition_type = self._expression_type(statement.condition, scope)
                if condition_type != "bool":
                    self._error(
                        statement.line,
                        statement.column,
                        "while condition must be bool",
                    )
                self._check_block(statement.body, scope, returns)
            else:
                self._error(
                    statement.line,
                    statement.column,
                    "expected Core AST; run desugaring first",
                )

    def _signature(self, function: FunctionDeclaration) -> FunctionType:
        parameter_types = tuple(self._annotation_type(param.annotation) for param in function.parameters)
        declared_result = (
            self._annotation_type(function.return_annotation, allow_void=True)
            if function.return_annotation is not None
            else None
        )
        return FunctionType(parameter_types, declared_result)

    def _check_function(self, function: FunctionDeclaration, parent: Environment,
                        receiver: ClassType | None = None) -> FunctionType:
        signature = receiver.methods[function.name] if receiver is not None else self._signature(function)
        parameter_types, declared_result = signature.parameters, signature.result
        if receiver is None:
            self._define(
                parent,
                function.name,
                signature,
                function.line,
                function.column,
            )

        local = Environment(parent)
        if receiver is not None:
            local.define("this", receiver)
        for parameter, parameter_type in zip(function.parameters, parameter_types):
            self._define(
                local,
                parameter.name,
                parameter_type,
                parameter.line,
                parameter.column,
            )

        returns = ReturnContext([])
        self._check_statements(
            function.body.statements,
            local,
            returns,
        )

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
                result = self._join(
                    result,
                    actual,
                    function.line,
                    function.column,
                    "return types",
                )

        if result != VOID and not self._always_returns(function.body.statements):
            self._error(
                function.line,
                function.column,
                f"function '{function.name}' may finish without returning a value",
            )
        checked = FunctionType(parameter_types, result)
        if receiver is not None:
            receiver.methods[function.name] = checked
        else:
            parent.values[function.name].value = checked
        return checked

    def _check_class(self, declaration: ClassDeclaration, scope: Environment) -> None:
        if scope is not self.global_scope:
            self._error(
                declaration.line,
                declaration.column,
                "class declarations must be top-level",
            )

        if declaration.name in self.classes:
            self._error(
                declaration.line,
                declaration.column,
                f"duplicate class '{declaration.name}'",
            )
        parent = None
        if declaration.parent is not None:
            parent = self.classes.get(declaration.parent)
            if parent is None or declaration.parent == declaration.name:
                self._error(
                    declaration.line,
                    declaration.column,
                    "parent must be a previously declared, different class (cycles are not allowed)",
                )
        info = ClassType(declaration.name, parent=parent)
        if parent is not None:
            info.fields.update(parent.fields)
            info.methods.update(parent.methods)
        self.classes[declaration.name] = info
        own_names = set()
        for member in [*declaration.fields, *declaration.methods]:
            if member.name in own_names:
                self._error(
                    member.line,
                    member.column,
                    f"duplicate member '{member.name}'",
                )
            own_names.add(member.name)
            if isinstance(member, FieldDeclaration):
                if member.name in info.fields or member.name in info.methods:
                    self._error(
                        member.line,
                        member.column,
                        "fields cannot redefine inherited members",
                    )
                info.fields[member.name] = self._annotation_type(member.annotation)
            else:
                if member.name in info.fields:
                    self._error(
                        member.line,
                        member.column,
                        "methods cannot replace fields",
                    )
                signature = self._signature(member)
                if member.name == "init":
                    if signature.result not in {None, VOID}:
                        self._error(
                            member.line,
                            member.column,
                            "init must return void",
                        )
                    signature = FunctionType(signature.parameters, VOID)
                info.methods[member.name] = signature
        for method in declaration.methods:
            signature = self._check_function(method, scope, info)
            inherited = parent.methods.get(method.name) if parent is not None else None
            if method.name != "init" and inherited is not None and signature != inherited:
                self._error(
                    method.line,
                    method.column,
                    f"override '{method.name}' must preserve its signature",
                )

    def _member_type(self, member: Member, scope: Environment, field_only: bool = False) -> ValueType:
        receiver = self._expression_type(member.receiver, scope)
        if not isinstance(receiver, ClassType):
            self._error(
                member.line,
                member.column,
                "member access requires an object",
            )

        if member.name in receiver.fields:
            return receiver.fields[member.name]

        if not field_only and member.name != "init" and member.name in receiver.methods:
            return receiver.methods[member.name]
        self._error(
            member.line,
            member.column,
            f"unknown or inaccessible member '{member.name}' on {receiver.name}",
        )

    def _check_block(self, block: Block, parent: Environment, returns: ReturnContext | None) -> None:
        self._check_statements(
            block.statements,
            Environment(parent),
            returns,
        )

    def _expression_type(self, expression: Expression, scope: Environment) -> ValueType:
        if isinstance(expression, Lazy):
            result = self._expression_type(expression.value, scope)
            self._require_value(
                result,
                expression.line,
                expression.column,
                "lazy expression",
            )
            return LazyType(result)

        if isinstance(expression, Force):
            result = self._expression_type(expression.value, scope)
            if not isinstance(result, LazyType):
                self._error(
                    expression.line,
                    expression.column,
                    "force requires a lazy value",
                )
            return result.element

        if isinstance(expression, Match):
            subject_type = self._expression_type(expression.subject, scope)
            if subject_type not in PRIMITIVES:
                self._error(
                    expression.line,
                    expression.column,
                    "match subject must be int, bool, or string",
                )

            if not expression.arms or expression.arms[-1].pattern is not None:
                self._error(
                    expression.line,
                    expression.column,
                    "match requires a final wildcard arm",
                )
            branch_types = []
            for index, arm in enumerate(expression.arms):
                if arm.pattern is None:
                    if index != len(expression.arms) - 1:
                        self._error(
                            arm.line,
                            arm.column,
                            "wildcard must appear only as the final arm",
                        )

                elif self._expression_type(arm.pattern, scope) != subject_type:
                    self._error(
                        arm.line,
                        arm.column,
                        "pattern type must match the subject type",
                    )
                # Even duplicate/unreachable arms must be well typed before execution.
                branch_type = self._expression_type(arm.body, scope)
                self._require_value(
                    branch_type,
                    arm.line,
                    arm.column,
                    "match arm result",
                )
                branch_types.append(branch_type)
            result = branch_types[0]
            for arm, actual in zip(expression.arms[1:], branch_types[1:]):
                result = self._join(
                    result,
                    actual,
                    arm.line,
                    arm.column,
                    "match arm results",
                )
            return result

        if isinstance(expression, Member):
            return self._member_type(expression, scope)

        if isinstance(expression, NewObject):
            info = self.classes.get(expression.name)
            if info is None:
                self._error(
                    expression.line,
                    expression.column,
                    f"unknown class '{expression.name}'",
                )
            self._check_arguments(
                expression.arguments,
                info.methods.get("init", FunctionType((), VOID)),
                scope,
                expression.line,
                expression.column,
            )
            return info

        if isinstance(expression, ConditionalExpression):
            condition = self._expression_type(expression.condition, scope)
            if condition != "bool":
                self._error(
                    expression.line,
                    expression.column,
                    "conditional expression condition must be bool",
                )
            then_type = self._expression_type(expression.then_value, scope)
            else_type = self._expression_type(expression.else_value, scope)
            self._require_value(
                then_type,
                expression.line,
                expression.column,
                "conditional result",
            )
            self._require_value(
                else_type,
                expression.line,
                expression.column,
                "conditional result",
            )
            return self._join(
                then_type,
                else_type,
                expression.line,
                expression.column,
                "conditional branches",
            )

        if isinstance(expression, MakeReference):
            if not isinstance(expression.target, Variable):
                self._error(
                    expression.line,
                    expression.column,
                    "ref requires a variable, not a temporary value",
                )
            target = self._expression_type(expression.target, scope)
            self._require_value(
                target,
                expression.line,
                expression.column,
                "reference target",
            )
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
                self._error(
                    expression.line,
                    expression.column,
                    f"undefined variable '{expression.name}'",
                )
            return cast(ValueType, binding.values[expression.name].value)

        if isinstance(expression, Lambda):
            parameter_types = tuple(self._annotation_type(param.annotation) for param in expression.parameters)
            local = Environment(scope)
            for parameter, parameter_type in zip(expression.parameters, parameter_types):
                self._define(
                    local,
                    parameter.name,
                    parameter_type,
                    parameter.line,
                    parameter.column,
                )
            result = self._expression_type(expression.body, local)
            self._require_value(
                result,
                expression.line,
                expression.column,
                "lambda result",
            )
            return FunctionType(parameter_types, result)

        if isinstance(expression, ListLiteral):
            if not expression.elements:
                return ListType(NEVER)
            element_type = self._expression_type(expression.elements[0], scope)
            self._require_value(
                element_type,
                expression.line,
                expression.column,
                "list element",
            )
            for element in expression.elements[1:]:
                next_type = self._expression_type(element, scope)
                self._require_value(
                    next_type,
                    element.line,
                    element.column,
                    "list element",
                )
                element_type = self._join(
                    element_type,
                    next_type,
                    element.line,
                    element.column,
                )
            return ListType(element_type)

        if isinstance(expression, Call):
            return self._call_type(expression, scope)

        if not isinstance(expression, Binary):
            self._error(
                expression.line,
                expression.column,
                "expected Core AST; run desugaring first",
            )
        left_type = self._expression_type(expression.left, scope)
        right_type = self._expression_type(expression.right, scope)
        operator = expression.operator
        if operator in {"+", "-", "*", "/"}:
            if left_type != "int" or right_type != "int":
                self._error(
                    expression.line,
                    expression.column,
                    f"operator '{operator}' requires int operands",
                )
            return "int"

        if operator in {"<", ">", "<=", ">="}:
            if left_type != "int" or right_type != "int":
                self._error(
                    expression.line,
                    expression.column,
                    f"operator '{operator}' requires int operands",
                )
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
                self._error(
                    call.line,
                    call.column,
                    "map expects a function and a list",
                )
            function_type = self._expression_type(call.arguments[0], scope)
            list_type = self._expression_type(call.arguments[1], scope)
            if not isinstance(function_type, FunctionType) or len(function_type.parameters) != 1:
                self._error(
                    call.line,
                    call.column,
                    "map's first argument must be a one-parameter function",
                )

            if not isinstance(list_type, ListType):
                self._error(
                    call.line,
                    call.column,
                    "map's second argument must be a list",
                )

            if function_type.result is None or function_type.result == VOID:
                self._error(
                    call.line,
                    call.column,
                    "map's function must return a value",
                )

            if list_type.element != NEVER and not self._assignable(function_type.parameters[0], list_type.element):
                self._error(
                    call.line,
                    call.column,
                    f"map function expects {self._show(function_type.parameters[0])} items but list contains {self._show(list_type.element)}",
                )
            return ListType(function_type.result)

        callee_type = self._expression_type(call.callee, scope)
        if not isinstance(callee_type, FunctionType):
            self._error(
                call.line,
                call.column,
                f"{self._show(callee_type)} is not callable",
            )
        return self._check_arguments(
            call.arguments,
            callee_type,
            scope,
            call.line,
            call.column,
        )

    def _check_arguments(self, arguments: list[Expression], signature: FunctionType,
                         scope: Environment, line: int, column: int) -> ValueType:
        if signature.result is None:
            self._error(
                line,
                column,
                "recursive or forward calls need an explicit result type",
            )

        if len(arguments) != len(signature.parameters):
            self._error(
                line,
                column,
                f"function expects {len(signature.parameters)} arguments but received {len(arguments)}",
            )
        for index, (argument, expected) in enumerate(zip(arguments, signature.parameters), 1):
            actual = self._expression_type(argument, scope)
            self._require_value(
                actual,
                argument.line,
                argument.column,
                f"argument {index}",
            )
            if not self._assignable(expected, actual):
                self._error(
                    argument.line,
                    argument.column,
                    f"argument {index} expects {self._show(expected)} but received {self._show(actual)}",
                )
        return signature.result


    def _annotation_type(self, annotation: TypeAnnotation, allow_void: bool = False) -> ValueType:
        if annotation.name in self.classes:
            return self.classes[annotation.name]

        if annotation.name == "ref" and annotation.element is not None:
            return ReferenceType(self._annotation_type(annotation.element))

        if annotation.name == "lazy" and annotation.element is not None:
            return LazyType(self._annotation_type(annotation.element))

        if annotation.name in PRIMITIVES or (allow_void and annotation.name == VOID):
            if annotation.parameters or annotation.element is not None or annotation.result is not None:
                self._error(
                    1,
                    1,
                    "malformed primitive type annotation",
                )
            return annotation.name

        if annotation.name == "list" and annotation.element is not None:
            element = self._annotation_type(annotation.element)
            return ListType(element)

        if annotation.name == "fn" and annotation.result is not None:
            parameters = tuple(self._annotation_type(param) for param in annotation.parameters)
            result = self._annotation_type(annotation.result, allow_void=True)
            return FunctionType(parameters, result)
        self._error(
            1,
            1,
            f"invalid type annotation '{annotation.name}'",
        )

    def _assignable(self, expected: ValueType, actual: ValueType) -> bool:
        if expected == actual:
            return True

        if isinstance(expected, ClassType) and isinstance(actual, ClassType):
            ancestor = actual.parent
            while ancestor is not None:
                if ancestor is expected:
                    return True
                ancestor = ancestor.parent

        if isinstance(expected, ListType) and isinstance(actual, ListType):
            return actual.element == NEVER or self._assignable(expected.element, actual.element)

        if isinstance(expected, LazyType) and isinstance(actual, LazyType):
            return self._assignable(expected.element, actual.element)
        return False

    def _join(
        self,
        left: ValueType,
        right: ValueType,
        line: int,
        column: int,
        context: str = "list elements",
    ) -> ValueType:
        # Find a shared type for expression branches and list elements.
        if left == right:
            return left

        if isinstance(left, ClassType) and isinstance(right, ClassType):
            ancestor: ClassType | None = left
            while ancestor is not None:
                if self._assignable(ancestor, right):
                    return ancestor
                ancestor = ancestor.parent

        if isinstance(left, ListType) and isinstance(right, ListType):
            if left.element == NEVER:
                return right

            if right.element == NEVER:
                return left
            return ListType(self._join(left.element, right.element, line, column, context))

        if isinstance(left, LazyType) and isinstance(right, LazyType):
            return LazyType(self._join(left.element, right.element, line, column, context))
        self._error(
            line,
            column,
            f"{context} must have one type, got {self._show(left)} and {self._show(right)}",
        )

    def _require_value(self, value_type: ValueType, line: int, column: int, context: str) -> None:
        if value_type in {VOID, MAP_BUILTIN}:
            self._error(
                line,
                column,
                f"{context} must have a value",
            )

    def _define(self, scope: Environment, name: str, value: ValueType, line: int, column: int) -> None:
        if name in scope.values:
            self._error(
                line,
                column,
                f"'{name}' is already defined in this scope",
            )
        scope.define(name, value)

    def _always_returns(self, statements: list[Statement]) -> bool:
        for statement in statements:
            if isinstance(statement, (Return, Throw)):
                return True

            if isinstance(statement, TryCatch):
                if self._always_returns(statement.body.statements) and self._always_returns(statement.handler.statements):
                    return True

            if isinstance(statement, Block) and self._always_returns(statement.statements):
                return True

            if isinstance(statement, If) and statement.else_block is not None:
                if self._always_returns(statement.then_block.statements) and self._always_returns(statement.else_block.statements):
                    return True
        return False

    @staticmethod
    def _show(value_type: ValueType) -> str:
        if isinstance(value_type, ClassType):
            return value_type.name

        if isinstance(value_type, ReferenceType):
            return f"ref[{TypeChecker._show(value_type.element)}]"

        if isinstance(value_type, LazyType):
            return f"lazy[{TypeChecker._show(value_type.element)}]"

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
