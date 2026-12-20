"""A small parent-linked environment shared by nested lexical scopes."""

from .memory import Cell


class Environment:
    def __init__(self, parent: "Environment | None" = None):
        self.parent = parent
        self.values: dict[str, Cell] = {}

    def define(self, name: str, value: object) -> None:
        self.values[name] = Cell(value)

    def find(self, name: str) -> "Environment | None":
        # Search the nearest scope first.
        if name in self.values:
            return self

        if self.parent is not None:
            return self.parent.find(name)
        return None

    def capture(self) -> "Environment":
        """Freeze visible names while sharing their live bindings for assignment."""
        captured = Environment(self.parent.capture() if self.parent is not None else None)
        captured.values = self.values.copy()
        return captured

    def assign(self, name: str, value: object) -> bool:
        scope = self.find(name)
        if scope is None:
            return False
        scope.values[name].value = value
        return True
