"""Turn NITLang source text into tokens with line and column positions."""

from dataclasses import dataclass

from .errors import SyntaxError


@dataclass
class Token:
    kind: str
    lexeme: str
    value: object
    line: int
    column: int


KEYWORDS = {
    "match": "MATCH",
    "lazy": "LAZY",
    "force": "FORCE",
    "class": "CLASS",
    "extends": "EXTENDS",
    "new": "NEW",
    "this": "THIS",
    "try": "TRY",
    "catch": "CATCH",
    "throw": "THROW",
    "let": "LET",
    "ref": "REF",
    "for": "FOR",
    "in": "IN",
    "range": "RANGE",
    "and": "AND",
    "func": "FUNC",
    "return": "RETURN",
    "lambda": "LAMBDA",
    "map": "MAP",
    "fn": "FN",
    "list": "LIST",
    "void": "TYPE",
    "int": "TYPE",
    "bool": "TYPE",
    "string": "TYPE",
    "true": "BOOLEAN",
    "false": "BOOLEAN",
    "if": "IF",
    "then": "THEN",
    "else": "ELSE",
    "while": "WHILE",
    "do": "DO",
    "print": "PRINT",
}

SINGLE_CHAR_TOKENS = {
    ".": "DOT",
    "+": "PLUS",
    "-": "MINUS",
    "*": "STAR",
    "/": "SLASH",
    "(": "LEFT_PAREN",
    ")": "RIGHT_PAREN",
    "[": "LEFT_BRACKET",
    "]": "RIGHT_BRACKET",
    "{": "LEFT_BRACE",
    "}": "RIGHT_BRACE",
    ",": "COMMA",
    ":": "COLON",
}


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.current = 0
        self.line = 1
        self.column = 1
        self.start = 0
        self.start_line = 1
        self.start_column = 1
        self.tokens: list[Token] = []


    def scan_tokens(self) -> list[Token]:
        while not self._at_end():
            self.start = self.current
            self.start_line = self.line
            self.start_column = self.column
            self._scan_token()
        self.tokens.append(Token("EOF", "", None, self.line, self.column))
        return self.tokens


    def _scan_token(self) -> None:
        char = self._advance()
        if char in " \t\f":
            return

        if char == "\r":
            if self._peek() == "\n":
                self._advance()
            self._newline()
            self._add("NEWLINE")

        elif char == "\n":
            self._newline()
            self._add("NEWLINE")

        elif char.isdecimal():
            self._number()

        elif char == '"':
            self._string()

        elif char.isalpha() or char == "_":
            self._identifier()

        elif char == ":" and self._match("="):
            self._add("COLON_EQUAL")

        elif char == "-" and self._match(">"):
            self._add("ARROW")

        elif char in SINGLE_CHAR_TOKENS:
            self._add(SINGLE_CHAR_TOKENS[char])

        elif char in "<>":
            if self._match("="): # <= >=
                self._add("LESS_EQUAL" if char == "<" else "GREATER_EQUAL")
            else: # < >
                self._add("LESS" if char == "<" else "GREATER")

        elif char in "=!":
            if self._match("="): # = == !=
                self._add("EQUAL_EQUAL" if char == "=" else "NOT_EQUAL")

            elif char == "=":
                self._add("EQUAL")
            else:
                self._error("expected '=' after '!'")
        else:
            self._error(f"unexpected character {char!r}")




    def _number(self) -> None:
        while self._peek().isdecimal():
            self._advance()
        text = self.source[self.start:self.current]
        self._add("INTEGER", int(text))

    def _identifier(self) -> None:
        while self._peek().isalnum() or self._peek() == "_":
            self._advance()
        text = self.source[self.start:self.current]
        kind = KEYWORDS.get(text, "IDENTIFIER")
        value: object = text
        if kind == "BOOLEAN":
            value = text == "true"
        self._add(kind, value)

    def _string(self) -> None:
        pieces: list[str] = []
        escapes = {'"': '"', "\\": "\\", "n": "\n", "t": "\t"}
        while not self._at_end() and self._peek() != '"':
            char = self._advance()
            if char in "\r\n":
                self._error("string literal cannot cross a line")

            if char == "\\":
                if self._at_end():
                    self._error("unterminated escape in string literal")
                escaped = self._advance()
                if escaped not in escapes:
                    self._error(f"unsupported string escape \\\\{escaped}")
                pieces.append(escapes[escaped])
            else:
                pieces.append(char)
        if self._at_end():
            self._error("unterminated string literal")
        self._advance()  # closing quote
        self._add("STRING", "".join(pieces))




    def _add(self, kind: str, value: object = None) -> None:
        text = self.source[self.start:self.current]
        self.tokens.append(Token(kind, text, value, self.start_line, self.start_column))

    def _error(self, message: str) -> None:
        raise SyntaxError(
            message.rstrip(),
            self.start_line,
            self.start_column,
        )

    def _advance(self) -> str:
        char = self.source[self.current]
        self.current += 1
        self.column += 1
        return char

    def _match(self, expected: str) -> bool:
        if self._peek() != expected:
            return False
        self._advance()
        return True

    def _peek(self) -> str:
        return "" if self._at_end() else self.source[self.current]

    def _at_end(self) -> bool:
        return self.current >= len(self.source)

    def _newline(self) -> None:
        self.line += 1
        self.column = 1
