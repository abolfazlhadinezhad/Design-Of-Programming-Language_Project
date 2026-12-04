"""A small parent-linked environment shared by nested lexical scopes."""


class Environment:
    def __init__(self, parent: "Environment | None" = None):
        self.parent = parent
        self.values: dict[str, object] = {}

    def define(self, name: str, value: object) -> None:
        self.values[name] = value

    def find(self, name: str) -> "Environment | None":
        if name in self.values:
            return self
        if self.parent is not None:
            return self.parent.find(name)
        return None

    def assign(self, name: str, value: object) -> bool:
        scope = self.find(name)
        if scope is None:
            return False
        scope.values[name] = value
        return True
