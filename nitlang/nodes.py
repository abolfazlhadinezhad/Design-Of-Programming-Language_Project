"""Small, explicit AST node classes for the Phase 01 language."""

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


Expression = Literal | Variable | Binary


@dataclass
class Let:
    name: str
    annotation: str | None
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


Statement = Let | Assign | Print | Block | If | While
