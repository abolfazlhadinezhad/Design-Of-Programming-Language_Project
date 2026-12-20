"""Recursive-descent parser for NITLang statements and expressions."""

from .errors import SyntaxError
from .lexer import Token
from .nodes import (
    Assign, Binary, Block, Call, Expression, ExpressionStatement, FunctionDeclaration,
    If, Lambda, Let, ListLiteral, Literal, Parameter, Print, Return, Statement,
    TypeAnnotation, Variable, While, MakeReference, ReferenceAssign, For, And,
    ClassDeclaration, FieldDeclaration, FieldAssign, Member, NewObject,
    Throw, TryCatch, Match, MatchArm, Lazy, Force,
)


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
                self._error(
                    self._peek(),
                    "expected a newline between statements",
                )
            self._skip_newlines()
        return statements


    def _statement(self) -> Statement:
        if self._match("THROW"):
            token = self._previous()
            return Throw(self._expression(), token.line, token.column)

        if self._match("TRY"):
            token = self._previous()
            body = self._required_block("expected a block after 'try'")
            self._skip_newlines()
            self._consume("CATCH", "expected 'catch' after the try block")
            name = self._consume("IDENTIFIER", "expected an exception variable after 'catch'")
            handler = self._required_block("expected a block after the catch variable")
            return TryCatch(
                body,
                name.lexeme,
                handler,
                token.line,
                token.column,
            )

        if self._match("CLASS"):
            return self._class(self._previous())

        if self._match("LET"):
            return self._let(self._previous())

        if self._match("FUNC"):
            return self._function(self._previous())

        if self._match("RETURN"):
            return self._return(self._previous())

        if self._match("PRINT"):
            return self._print(self._previous())

        if self._match("IF"):
            return self._if(self._previous())

        if self._match("WHILE"):
            return self._while(self._previous())

        if self._match("FOR"):
            return self._for(self._previous())

        if self._match("LEFT_BRACE"):
            return self._block(self._previous())

        if self._check("IDENTIFIER") and self._check_next("EQUAL"):
            name = self._advance()
            self._advance()  # '='
            self._skip_newlines()
            return Assign(
                name.lexeme,
                self._expression(),
                name.line,
                name.column,
            )
        token = self._peek()
        expression = self._expression()
        if self._match("EQUAL"):
            if not isinstance(expression, Member):
                self._error(
                    token,
                    "assignment requires a variable or field",
                )
            self._skip_newlines()
            return FieldAssign(
                expression,
                self._expression(),
                token.line,
                token.column,
            )

        if self._match("COLON_EQUAL"):
            self._skip_newlines()
            return ReferenceAssign(
                expression,
                self._expression(),
                token.line,
                token.column,
            )

        if isinstance(expression, (Call, NewObject, Force)):
            return ExpressionStatement(expression, token.line, token.column)
        self._error(
            token,
            "only function calls may be used as expression statements",
        )





    def _let(self, keyword: Token) -> Let:
        name = self._consume("IDENTIFIER", "expected a variable name after 'let'")
        annotation = None
        if self._match("COLON"):
            annotation = self._type_annotation()
        self._consume("EQUAL", "expected '=' in variable declaration")
        self._skip_newlines()
        initializer = self._expression()
        return Let(
            name.lexeme,
            annotation,
            initializer,
            keyword.line,
            keyword.column,
        )

    def _function(self, keyword: Token) -> FunctionDeclaration:
        name = self._consume("IDENTIFIER", "expected a function name after 'func'")
        parameters = self._parameters()
        return_annotation = self._type_after_colon()
        self._consume("EQUAL", "expected '=' before the function body")
        body = self._required_block("expected a block as the function body")
        return FunctionDeclaration(
            name.lexeme,
            parameters,
            return_annotation,
            body,
            keyword.line,
            keyword.column,
        )

    def _class(self, keyword: Token) -> ClassDeclaration:
        name = self._consume("IDENTIFIER", "expected a class name")
        parent = self._consume("IDENTIFIER", "expected a parent class name").lexeme if self._match("EXTENDS") else None
        self._skip_newlines()
        self._consume("LEFT_BRACE", "expected '{' after the class name")
        fields, methods = [], []
        self._skip_newlines()
        while not self._check("RIGHT_BRACE") and not self._check("EOF"):
            if self._match("LET"):
                field = self._consume("IDENTIFIER", "expected a field name")
                self._consume("COLON", "expected a type annotation for the field")
                fields.append(FieldDeclaration(field.lexeme, self._type_annotation(), field.line, field.column))

            elif self._match("FUNC"):
                methods.append(self._function(self._previous()))
            else:
                self._error(
                    self._peek(),
                    "class bodies contain typed fields and methods",
                )

            if not self._check("RIGHT_BRACE") and not self._check("NEWLINE"):
                self._error(
                    self._peek(),
                    "expected a newline between class members",
                )
            self._skip_newlines()
        self._consume("RIGHT_BRACE", "expected '}' after class members")
        return ClassDeclaration(
            name.lexeme,
            fields,
            methods,
            keyword.line,
            keyword.column,
            parent,
        )

    def _return(self, keyword: Token) -> Return:
        if self._check("NEWLINE") or self._check("RIGHT_BRACE") or self._check("EOF"):
            return Return(None, keyword.line, keyword.column)
        return Return(self._expression(), keyword.line, keyword.column)

    def _parameters(self) -> list[Parameter]:
        self._consume("LEFT_PAREN", "expected '(' before parameters")
        parameters: list[Parameter] = []
        self._skip_newlines()
        if not self._check("RIGHT_PAREN"):
            while True:
                name = self._consume("IDENTIFIER", "expected a parameter name")
                self._consume("COLON", "expected ':' before the parameter type")
                annotation = self._type_annotation()
                parameters.append(Parameter(name.lexeme, annotation, name.line, name.column))
                self._skip_newlines()
                if not self._match("COMMA"):
                    break
                self._skip_newlines()
        self._consume("RIGHT_PAREN", "expected ')' after parameters")
        return parameters

    def _type_after_colon(self) -> TypeAnnotation | None:
        if self._match("COLON"):
            return self._type_annotation()
        return None

    def _type_annotation(self) -> TypeAnnotation:
        if self._match("IDENTIFIER"):
            return TypeAnnotation(self._previous().lexeme, [])

        if self._match("REF"):
            self._consume("LEFT_BRACKET", "expected '[' after reference type")
            element = self._type_annotation()
            self._consume("RIGHT_BRACKET", "expected ']' after reference target type")
            return TypeAnnotation("ref", [], element=element)

        if self._match("LAZY"):
            self._consume("LEFT_BRACKET", "expected '[' after 'lazy'")
            element = self._type_annotation()
            self._consume("RIGHT_BRACKET", "expected ']' after lazy value type")
            return TypeAnnotation("lazy", [], element=element)

        if self._match("TYPE"):
            return TypeAnnotation(self._previous().lexeme, [])

        if self._match("LIST"):
            self._consume("LEFT_BRACKET", "expected '[' after 'list'")
            element = self._type_annotation()
            self._consume("RIGHT_BRACKET", "expected ']' after list element type")
            return TypeAnnotation("list", [], element=element)

        if self._match("FN"):
            self._consume("LEFT_PAREN", "expected '(' after 'fn'")
            parameters: list[TypeAnnotation] = []
            if not self._check("RIGHT_PAREN"):
                while True:
                    parameters.append(self._type_annotation())
                    if not self._match("COMMA"):
                        break
            self._consume("RIGHT_PAREN", "expected ')' after function parameter types")
            self._consume("ARROW", "expected '->' before the function result type")
            result = self._type_annotation()
            return TypeAnnotation("fn", parameters, result=result)
        self._error(
            self._peek(),
            "expected a primitive, function, or list type",
        )

    def _print(self, keyword: Token) -> Print:
        self._consume("LEFT_PAREN", "expected '(' after 'print'")
        value = self._expression()
        self._skip_newlines()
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
        return If(
            condition,
            then_block,
            else_block,
            keyword.line,
            keyword.column,
        )

    def _while(self, keyword: Token) -> While:
        condition = self._expression()
        self._consume("DO", "expected 'do' after the while condition")
        body = self._required_block("expected a block after 'do'")
        return While(condition, body, keyword.line, keyword.column)

    def _for(self, keyword: Token) -> For:
        name = self._consume("IDENTIFIER", "expected a loop variable after 'for'")
        self._consume("IN", "expected 'in' after the loop variable")
        self._consume("RANGE", "expected 'range' after 'in'")
        self._consume("LEFT_PAREN", "expected '(' after 'range'")
        self._skip_newlines()
        start = self._expression()
        self._skip_newlines()
        self._consume("COMMA", "expected ',' between range bounds")
        self._skip_newlines()
        end = self._expression()
        self._skip_newlines()
        self._consume("RIGHT_PAREN", "expected ')' after range bounds")
        body = self._required_block("expected a block as the for body")
        return For(
            name.lexeme,
            start,
            end,
            body,
            keyword.line,
            keyword.column,
        )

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
                self._error(
                    self._peek(),
                    "expected a newline between statements",
                )
            self._skip_newlines()
        self._consume("RIGHT_BRACE", "expected '}' to close the block")
        return Block(statements, opening.line, opening.column)

    def _expression(self):
        # Each precedence level delegates operands to the tighter level below it.
        expression = self._equality()
        while self._match("AND"):
            operator = self._previous()
            self._skip_newlines()
            expression = And(
                expression,
                self._equality(),
                operator.line,
                operator.column,
            )
        return expression

    def _equality(self):
        expression = self._comparison()
        while self._match("EQUAL_EQUAL", "NOT_EQUAL"):
            operator = self._previous()
            self._skip_newlines()
            right = self._comparison()
            expression = Binary(
                expression,
                operator.lexeme,
                right,
                operator.line,
                operator.column,
            )
        return expression

    def _comparison(self):
        expression = self._term()
        while self._match("LESS", "GREATER", "LESS_EQUAL", "GREATER_EQUAL"):
            operator = self._previous()
            self._skip_newlines()
            right = self._term()
            expression = Binary(
                expression,
                operator.lexeme,
                right,
                operator.line,
                operator.column,
            )
        return expression

    def _term(self):
        expression = self._factor()
        while self._match("PLUS", "MINUS"):
            operator = self._previous()
            self._skip_newlines()
            right = self._factor()
            expression = Binary(
                expression,
                operator.lexeme,
                right,
                operator.line,
                operator.column,
            )
        return expression

    def _factor(self):
        expression = self._unary()
        while self._match("STAR", "SLASH"):
            operator = self._previous()
            self._skip_newlines()
            right = self._unary()
            expression = Binary(
                expression,
                operator.lexeme,
                right,
                operator.line,
                operator.column,
            )
        return expression

    def _unary(self):
        if self._match("REF"):
            token = self._previous()
            return MakeReference(self._unary(), token.line, token.column)
        return self._primary()

    def _primary(self):
        if self._match("INTEGER", "STRING", "BOOLEAN"):
            token = self._previous()
            expression = Literal(token.value, token.line, token.column)

        elif self._match("MATCH"):
            expression = self._match_expression(self._previous())

        elif self._match("LAZY", "FORCE"):
            token = self._previous()
            self._consume("LEFT_PAREN", "expected '(' after lazy or force")
            self._skip_newlines()
            value = self._expression()
            self._skip_newlines()
            self._consume("RIGHT_PAREN", "expected ')' after lazy or force operand")
            node = Lazy if token.kind == "LAZY" else Force
            expression = node(value, token.line, token.column)

        elif self._match("IDENTIFIER", "MAP", "THIS"):
            token = self._previous()
            expression = Variable(token.lexeme, token.line, token.column)

        elif self._match("NEW"):
            token = self._previous()
            name = self._consume("IDENTIFIER", "expected a class name after 'new'")
            self._consume("LEFT_PAREN", "expected '(' before constructor arguments")
            expression = NewObject(
                name.lexeme,
                self._arguments(),
                token.line,
                token.column,
            )

        elif self._match("LAMBDA"):
            token = self._previous()
            parameters = self._parameters()
            self._consume("ARROW", "expected '->' after lambda parameters")
            self._skip_newlines()
            expression = Lambda(
                parameters,
                self._expression(),
                token.line,
                token.column,
            )

        elif self._match("LEFT_PAREN"):
            self._skip_newlines()
            expression = self._expression()
            self._skip_newlines()
            self._consume("RIGHT_PAREN", "expected ')' after the expression")

        elif self._match("LEFT_BRACKET"):
            token = self._previous()
            expression = self._list_literal(token)
        else:
            self._error(
                self._peek(),
                "expected a value, lambda, list, or parenthesized expression",
            )
        return self._postfix(expression)

    def _match_expression(self, keyword: Token) -> Match:
        subject = self._expression()
        self._skip_newlines()
        self._consume("LEFT_BRACE", "expected '{' after the match subject")
        arms: list[MatchArm] = []
        self._skip_newlines()
        while not self._check("RIGHT_BRACE") and not self._check("EOF"):
            token = self._peek()
            if self._match("INTEGER", "STRING", "BOOLEAN"):
                pattern = Literal(token.value, token.line, token.column)

            elif self._match("MINUS"):
                integer = self._consume("INTEGER", "expected an integer literal after '-' in a pattern")
                pattern = Literal(-integer.value, token.line, token.column)

            elif self._check("IDENTIFIER") and token.lexeme == "_":
                self._advance()
                pattern = None
            else:
                self._error(
                    token,
                    "expected an int, bool, string literal, or '_' pattern",
                )
            self._consume("ARROW", "expected '->' after the match pattern")
            self._skip_newlines()
            arms.append(MatchArm(pattern, self._expression(), token.line, token.column))
            if not self._check("RIGHT_BRACE") and not self._check("NEWLINE"):
                self._error(
                    self._peek(),
                    "expected a newline between match arms",
                )
            self._skip_newlines()
        self._consume("RIGHT_BRACE", "expected '}' after match arms")
        return Match(subject, arms, keyword.line, keyword.column)

    def _postfix(self, expression: Expression) -> Expression:
        while True:
            if self._match("DOT"):
                name = self._consume("IDENTIFIER", "expected a member name after '.'")
                expression = Member(
                    expression,
                    name.lexeme,
                    name.line,
                    name.column,
                )

            elif self._match("LEFT_PAREN"):
                opening = self._previous()
                expression = Call(
                    expression,
                    self._arguments(),
                    opening.line,
                    opening.column,
                )
            else:
                break
        return expression

    def _arguments(self) -> list[Expression]:
        arguments: list[Expression] = []
        self._skip_newlines()
        if not self._check("RIGHT_PAREN"):
            while True:
                arguments.append(self._expression())
                self._skip_newlines()
                if not self._match("COMMA"):
                    break
                self._skip_newlines()
        self._consume("RIGHT_PAREN", "expected ')' after arguments")
        return arguments

    def _list_literal(self, opening: Token) -> ListLiteral:
        elements: list[Expression] = []
        self._skip_newlines()
        if not self._check("RIGHT_BRACKET"):
            while True:
                elements.append(self._expression())
                self._skip_newlines()
                if not self._match("COMMA"):
                    break
                self._skip_newlines()
        self._consume("RIGHT_BRACKET", "expected ']' after list elements")
        return ListLiteral(elements, opening.line, opening.column)


    def _skip_newlines(self) -> None:
        while self._match("NEWLINE"):
            pass

    def _consume(self, kind: str, message: str) -> Token:
        if self._check(kind):
            return self._advance()
        self._error(
            self._peek(),
            message,
        )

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
