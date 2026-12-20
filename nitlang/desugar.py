"""Lower surface syntax to core nodes before type checking or execution."""

from dataclasses import replace

from .nodes import (
    And, Assign, Binary, Block, Call, ConditionalExpression, CoreExpression, CoreStatement, Expression, ExpressionStatement, For,
    FunctionDeclaration, If, Lambda, Let, ListLiteral, Literal, MakeReference,
    Print, ReferenceAssign, Return, Statement, TypeAnnotation, Variable, While,
    ClassDeclaration, FieldAssign, Member, NewObject,
    Throw, TryCatch, Match, Lazy, Force,
)


class Desugarer:
    def __init__(self):
        self._counter = 0

    def desugar(self, statements: list[Statement]) -> list[CoreStatement]:
        return [self._statement(statement) for statement in statements]

    def _fresh(self, label: str) -> str:
        # '$' is not legal in source identifiers, so user names cannot collide.
        name = f"$for_{label}_{self._counter}"
        self._counter += 1
        return name

    def _block(self, block: Block) -> Block:
        return replace(
            block,
            statements=self.desugar(block.statements),
        )

    def _statement(self, statement: Statement) -> CoreStatement:
        if isinstance(statement, Throw):
            return replace(
                statement,
                value=self._expression(statement.value),
            )

        if isinstance(statement, TryCatch):
            return replace(
                statement,
                body=self._block(statement.body),
                handler=self._block(statement.handler),
            )

        if isinstance(statement, ClassDeclaration):
            return replace(
                statement,
                methods=[self._statement(method) for method in statement.methods],
            )

        if isinstance(statement, FieldAssign):
            return replace(
                statement,
                target=self._expression(statement.target),
                value=self._expression(statement.value),
            )

        if isinstance(statement, For):
            return self._for(statement)

        if isinstance(statement, Block):
            return self._block(statement)

        if isinstance(statement, FunctionDeclaration):
            return replace(
                statement,
                body=self._block(statement.body),
            )

        if isinstance(statement, If):
            return replace(
                statement,
                condition=self._expression(statement.condition),
                then_block=self._block(statement.then_block),
                else_block=self._block(statement.else_block) if statement.else_block else None,
            )

        if isinstance(statement, While):
            return replace(
                statement,
                condition=self._expression(statement.condition),
                body=self._block(statement.body),
            )

        if isinstance(statement, Let):
            return replace(
                statement,
                initializer=self._expression(statement.initializer),
            )

        if isinstance(statement, ReferenceAssign):
            return replace(
                statement,
                target=self._expression(statement.target),
                value=self._expression(statement.value),
            )

        if isinstance(statement, Assign):
            return replace(
                statement,
                value=self._expression(statement.value),
            )

        if isinstance(statement, Return):
            return replace(
                statement,
                value=self._expression(statement.value) if statement.value is not None else None,
            )

        if isinstance(statement, Print):
            return replace(
                statement,
                value=self._expression(statement.value),
            )

        if isinstance(statement, ExpressionStatement):
            return replace(
                statement,
                expression=self._expression(statement.expression),
            )
        raise ValueError(f"unknown statement node: {type(statement).__name__}")

    def _expression(self, expression: Expression) -> CoreExpression:
        if isinstance(expression, (Lazy, Force)):
            return replace(
                expression,
                value=self._expression(expression.value),
            )

        if isinstance(expression, Match):
            return replace(
                expression,
                subject=self._expression(expression.subject),
                arms=[replace(arm, body=self._expression(arm.body)) for arm in expression.arms],
            )

        if isinstance(expression, Member):
            return replace(
                expression,
                receiver=self._expression(expression.receiver),
            )

        if isinstance(expression, NewObject):
            return replace(
                expression,
                arguments=[self._expression(arg) for arg in expression.arguments],
            )

        if isinstance(expression, And):
            return ConditionalExpression(
                self._expression(expression.left),
                self._expression(expression.right),
                Literal(False, expression.line, expression.column),
                expression.line,
                expression.column,
            )

        if isinstance(expression, ConditionalExpression):
            return replace(
                expression,
                condition=self._expression(expression.condition),
                then_value=self._expression(expression.then_value),
                else_value=self._expression(expression.else_value),
            )

        if isinstance(expression, (Literal, Variable)):
            return expression

        if isinstance(expression, Binary):
            return replace(
                expression,
                left=self._expression(expression.left),
                right=self._expression(expression.right),
            )

        if isinstance(expression, Lambda):
            return replace(
                expression,
                body=self._expression(expression.body),
            )

        if isinstance(expression, Call):
            return replace(
                expression,
                callee=self._expression(expression.callee),
                arguments=[self._expression(arg) for arg in expression.arguments],
            )

        if isinstance(expression, ListLiteral):
            return replace(
                expression,
                elements=[self._expression(item) for item in expression.elements],
            )

        if isinstance(expression, MakeReference):
            return replace(
                expression,
                target=self._expression(expression.target),
            )
        raise ValueError(f"unknown expression node: {type(expression).__name__}")

    def _for(self, statement: For) -> Block:
        line, column = statement.line, statement.column
        index_name, end_name = self._fresh("index"), self._fresh("end")
        index = Variable(index_name, line, column)
        end = Variable(end_name, line, column)
        # Bounds are evaluated once, left to right, before the iterator exists.
        integer = TypeAnnotation("int", [])
        return Block(
            [
                Let(
                    index_name,
                    integer,
                    self._expression(statement.start),
                    line,
                    column,
                ),
                Let(
                    end_name,
                    integer,
                    self._expression(statement.end),
                    line,
                    column,
                ),
                While(
                    Binary(index, "<", end, line, column),
                    Block(
                        [
                            Let(statement.name, integer, index, line, column),
                            self._block(statement.body),
                            Assign(
                                index_name,
                                Binary(index, "+", Literal(1, line, column), line, column),
                                line,
                                column,
                            ),
                        ],
                        line,
                        column,
                    ),
                    line,
                    column,
                ),
            ],
            line,
            column,
        )
