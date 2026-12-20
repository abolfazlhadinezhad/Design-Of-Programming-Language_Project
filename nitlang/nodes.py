"""Small, explicit AST node classes for the implemented NITLang syntax."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Literal:
    value: int | bool | str
    line: int
    column: int


@dataclass
class Variable:
    name: str
    line: int
    column: int


@dataclass
class Binary:
    left: "Expression"
    operator: str
    right: "Expression"
    line: int
    column: int


@dataclass
class TypeAnnotation:
    name: str
    parameters: list[TypeAnnotation]
    result: TypeAnnotation | None = None
    element: TypeAnnotation | None = None


@dataclass
class Parameter:
    name: str
    annotation: TypeAnnotation
    line: int
    column: int


@dataclass
class Lambda:
    parameters: list[Parameter]
    body: Expression
    line: int
    column: int


@dataclass
class Call:
    callee: Expression
    arguments: list[Expression]
    line: int
    column: int


@dataclass
class ListLiteral:
    elements: list[Expression]
    line: int
    column: int


@dataclass
class MakeReference:
    target: Expression
    line: int
    column: int


@dataclass
class ConditionalExpression:
    condition: Expression
    then_value: Expression
    else_value: Expression
    line: int
    column: int


@dataclass
class And:
    left: Expression
    right: Expression
    line: int
    column: int


@dataclass
class Member:
    receiver: Expression
    name: str
    line: int
    column: int


@dataclass
class NewObject:
    name: str
    arguments: list[Expression]
    line: int
    column: int


@dataclass
class MatchArm:
    # None is the wildcard; literal patterns introduce no bindings.
    pattern: Literal | None
    body: Expression
    line: int
    column: int


@dataclass
class Match:
    subject: Expression
    arms: list[MatchArm]
    line: int
    column: int


@dataclass
class Lazy:
    value: Expression
    line: int
    column: int


@dataclass
class Force:
    value: Expression
    line: int
    column: int


CoreExpression = Literal | Variable | Binary | Lambda | Call | ListLiteral | MakeReference | ConditionalExpression | Member | NewObject | Match | Lazy | Force
Expression = CoreExpression | And


@dataclass
class Let:
    name: str
    annotation: TypeAnnotation | None
    initializer: Expression
    line: int
    column: int


@dataclass
class Assign:
    name: str
    value: Expression
    line: int
    column: int


@dataclass
class ReferenceAssign:
    target: Expression
    value: Expression
    line: int
    column: int


@dataclass
class FunctionDeclaration:
    name: str
    parameters: list[Parameter]
    return_annotation: TypeAnnotation | None
    body: Block
    line: int
    column: int


@dataclass
class Return:
    value: Expression | None
    line: int
    column: int


@dataclass
class ExpressionStatement:
    expression: Expression
    line: int
    column: int


@dataclass
class Print:
    value: Expression
    line: int
    column: int


@dataclass
class Block:
    statements: list["Statement"]
    line: int
    column: int


@dataclass
class If:
    condition: Expression
    then_block: Block
    else_block: Block | None
    line: int
    column: int


@dataclass
class While:
    condition: Expression
    body: Block
    line: int
    column: int


@dataclass
class For:
    name: str
    start: Expression
    end: Expression
    body: Block
    line: int
    column: int


@dataclass
class FieldDeclaration:
    name: str
    annotation: TypeAnnotation
    line: int
    column: int


@dataclass
class ClassDeclaration:
    name: str
    fields: list[FieldDeclaration]
    methods: list[FunctionDeclaration]
    line: int
    column: int
    parent: str | None = None


@dataclass
class FieldAssign:
    target: Member
    value: Expression
    line: int
    column: int


@dataclass
class Throw:
    value: Expression
    line: int
    column: int


@dataclass
class TryCatch:
    body: Block
    name: str
    handler: Block
    line: int
    column: int


CoreStatement = Let | Assign | ReferenceAssign | FunctionDeclaration | Return | ExpressionStatement | Print | Block | If | While | ClassDeclaration | FieldAssign | Throw | TryCatch
Statement = CoreStatement | For
