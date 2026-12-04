"""Recursive-descent parser for NITLang statements and expressions."""

from .errors import SyntaxError
from .lexer import Token
from .nodes import Assign, Binary, Block, If, Let, Literal, Print, Statement, Variable, While


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.current = 0

    def parse(self) -> list[Statement]:
        statements: list[Statement] = []
        self._skip_newlines()
        while not self._check("EOF"):
            statements.append(self._statement())
            if not self._check("EOF") and not self._check("RIGHT_BRACE") and not self._check("NEWLINE"):
                self._error(self._peek(), "expected a newline between statements")
            self._skip_newlines()
        return statements

    def _statement(self) -> Statement:
        if self._match("LET"):
            return self._let(self._previous())
        if self._match("PRINT"):
            return self._print(self._previous())
        if self._match("IF"):
            return self._if(self._previous())
        if self._match("WHILE"):
            return self._while(self._previous())
        if self._match("LEFT_BRACE"):
            return self._block(self._previous())
        if self._check("IDENTIFIER") and self._check_next("EQUAL"):
            name = self._advance()
            self._advance()  # '='
            return Assign(name.lexeme, self._expression(), name.line, name.column)
        self._error(self._peek(), "expected let, assignment, print, if, while, or a block")

    def _let(self, keyword: Token) -> Let:
        name = self._consume("IDENTIFIER", "expected a variable name after 'let'")
        annotation = None
        if self._match("COLON"):
            annotation = self._consume("TYPE", "expected int, bool, or string after ':'").lexeme
        self._consume("EQUAL", "expected '=' in variable declaration")
        initializer = self._expression()
        return Let(name.lexeme, annotation, initializer, keyword.line, keyword.column)

    def _print(self, keyword: Token) -> Print:
        self._consume("LEFT_PAREN", "expected '(' after 'print'")
        value = self._expression()
        self._consume("RIGHT_PAREN", "expected ')' after the printed value")
        return Print(value, keyword.line, keyword.column)

    def _if(self, keyword: Token) -> If:
        condition = self._expression()
        self._consume("THEN", "expected 'then' after the if condition")
        then_block = self._required_block("expected a block after 'then'")
        else_block = None
        lookahead = self.current
        while self.tokens[lookahead].kind == "NEWLINE":
            lookahead += 1
        if self.tokens[lookahead].kind == "ELSE":
            self.current = lookahead + 1
            else_block = self._required_block("expected a block after 'else'")
        return If(condition, then_block, else_block, keyword.line, keyword.column)

    def _while(self, keyword: Token) -> While:
        condition = self._expression()
        self._consume("DO", "expected 'do' after the while condition")
        body = self._required_block("expected a block after 'do'")
        return While(condition, body, keyword.line, keyword.column)

    def _required_block(self, message: str) -> Block:
        self._skip_newlines()
        token = self._consume("LEFT_BRACE", message)
        return self._block(token)

    def _block(self, opening: Token) -> Block:
        statements: list[Statement] = []
        self._skip_newlines()
        while not self._check("RIGHT_BRACE") and not self._check("EOF"):
            statements.append(self._statement())
            if not self._check("RIGHT_BRACE") and not self._check("NEWLINE"):
                self._error(self._peek(), "expected a newline between statements")
            self._skip_newlines()
        self._consume("RIGHT_BRACE", "expected '}' to close the block")
        return Block(statements, opening.line, opening.column)

    def _expression(self):
        return self._equality()

    def _equality(self):
        expression = self._comparison()
        while self._match("EQUAL_EQUAL", "NOT_EQUAL"):
            operator = self._previous()
            right = self._comparison()
            expression = Binary(expression, operator.lexeme, right, operator.line, operator.column)
        return expression

    def _comparison(self):
        expression = self._term()
        while self._match("LESS", "GREATER", "LESS_EQUAL", "GREATER_EQUAL"):
            operator = self._previous()
            right = self._term()
            expression = Binary(expression, operator.lexeme, right, operator.line, operator.column)
        return expression

    def _term(self):
        expression = self._factor()
        while self._match("PLUS", "MINUS"):
            operator = self._previous()
            right = self._factor()
            expression = Binary(expression, operator.lexeme, right, operator.line, operator.column)
        return expression

    def _factor(self):
        expression = self._primary()
        while self._match("STAR", "SLASH"):
            operator = self._previous()
            right = self._primary()
            expression = Binary(expression, operator.lexeme, right, operator.line, operator.column)
        return expression

    def _primary(self):
        if self._match("INTEGER", "STRING", "BOOLEAN"):
            token = self._previous()
            return Literal(token.value, token.line, token.column)
        if self._match("IDENTIFIER"):
            token = self._previous()
            return Variable(token.lexeme, token.line, token.column)
        if self._match("LEFT_PAREN"):
            expression = self._expression()
            self._consume("RIGHT_PAREN", "expected ')' after the expression")
            return expression
        self._error(self._peek(), "expected an integer, boolean, string, identifier, or parenthesized expression")

    def _skip_newlines(self) -> None:
        while self._match("NEWLINE"):
            pass

    def _consume(self, kind: str, message: str) -> Token:
        if self._check(kind):
            return self._advance()
        self._error(self._peek(), message)

    def _match(self, *kinds: str) -> bool:
        if any(self._check(kind) for kind in kinds):
            self._advance()
            return True
        return False

    def _check(self, kind: str) -> bool:
        return self._peek().kind == kind

    def _check_next(self, kind: str) -> bool:
        return self.tokens[min(self.current + 1, len(self.tokens) - 1)].kind == kind

    def _advance(self) -> Token:
        if not self._check("EOF"):
            self.current += 1
        return self._previous()

    def _peek(self) -> Token:
        return self.tokens[self.current]

    def _previous(self) -> Token:
        return self.tokens[self.current - 1]

    @staticmethod
    def _error(token: Token, message: str):
        raise SyntaxError(message, token.line, token.column)
