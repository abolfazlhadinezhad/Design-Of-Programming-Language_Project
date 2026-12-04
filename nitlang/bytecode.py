"""The VM's small instruction set and a readable bytecode listing."""

from dataclasses import dataclass
from enum import Enum


class OpCode(str, Enum):
    PUSH_CONST = "PUSH_CONST"
    LOAD = "LOAD"
    DEFINE = "DEFINE"
    STORE = "STORE"
    ADD = "ADD"
    SUB = "SUB"
    MUL = "MUL"
    DIV = "DIV"
    EQ = "EQ"
    NE = "NE"
    LT = "LT"
    GT = "GT"
    LE = "LE"
    GE = "GE"
    JUMP = "JUMP"
    JUMP_IF_FALSE = "JUMP_IF_FALSE"
    PRINT = "PRINT"
    ENTER_SCOPE = "ENTER_SCOPE"
    EXIT_SCOPE = "EXIT_SCOPE"
    HALT = "HALT"


@dataclass(frozen=True)
class Instruction:
    opcode: OpCode
    operand: int | bool | str | None = None
    line: int | None = None
    column: int | None = None


BINARY_OPS = {
    "+": OpCode.ADD, "-": OpCode.SUB, "*": OpCode.MUL, "/": OpCode.DIV,
    "==": OpCode.EQ, "!=": OpCode.NE, "<": OpCode.LT, ">": OpCode.GT,
    "<=": OpCode.LE, ">=": OpCode.GE,
}


def disassemble(instructions: list[Instruction]) -> str:
    """Show absolute, zero-based instruction addresses and escaped operands."""
    lines = []
    for pc, instruction in enumerate(instructions):
        operand = "" if instruction.operand is None else f" {instruction.operand!r}"
        lines.append(f"{pc:04d} {instruction.opcode.value}{operand}")
    return "\n".join(lines)
