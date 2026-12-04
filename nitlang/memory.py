"""A memory location stores a value; environments bind variable names to it."""

from dataclasses import dataclass


@dataclass(eq=False)
class Cell:
    value: object
