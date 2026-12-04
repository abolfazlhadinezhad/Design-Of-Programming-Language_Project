"""A small parent-linked environment shared by nested lexical scopes."""


class Environment:
    def __init__(self, parent: "Environment | None" = None):
        self.parent = parent
        self.values: dict[str, object] = {}
        self._visible_names: frozenset[str] | None = None

    def define(self, name: str, value: object) -> None:
        self.values[name] = value

    def find(self, name: str) -> "Environment | None":
        if name in self.values and (self._visible_names is None or name in self._visible_names):
            return self
        if self.parent is not None:
            return self.parent.find(name)
        return None

    def capture(self) -> "Environment":
        """Freeze visible names while sharing their live bindings for assignment."""
        if self._visible_names is not None:
            return self
        captured = Environment(self.parent.capture() if self.parent is not None else None)
        captured.values = self.values
        captured._visible_names = frozenset(self.values)
        return captured

    def assign(self, name: str, value: object) -> bool:
        scope = self.find(name)
        if scope is None:
            return False
        scope.values[name] = value
        return True
