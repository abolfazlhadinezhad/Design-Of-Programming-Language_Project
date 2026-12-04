"""Errors that can be reported to a NITLang program's author."""


class NITLangError(Exception):
    kind = "NITLang error"

    def __init__(self, message: str, line: int | None = None, column: int | None = None):
        self.message = message
        self.line = line
        self.column = column
        super().__init__(message)

    def __str__(self) -> str:
        if self.line is None:
            return f"{self.kind}: {self.message}"
        return f"{self.kind} at {self.line}:{self.column}: {self.message}"


class SyntaxError(NITLangError):
    kind = "Syntax Error"


class TypeError(NITLangError):
    kind = "Type Error"


class RuntimeError(NITLangError):
    kind = "Runtime Error"


class UnsupportedFeature(NITLangError):
    kind = "Unsupported Feature"
