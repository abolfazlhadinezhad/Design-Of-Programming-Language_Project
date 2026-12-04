import unittest

from nitlang.errors import SyntaxError
from nitlang.lexer import Lexer


class LexerTests(unittest.TestCase):
    def test_scans_literals_keywords_and_punctuation(self):
        tokens = Lexer('let n:int = 12\nprint(true)\n"hi\\nthere"').scan_tokens()
        self.assertEqual(
            [token.kind for token in tokens],
            ["LET", "IDENTIFIER", "COLON", "TYPE", "EQUAL", "INTEGER", "NEWLINE",
             "PRINT", "LEFT_PAREN", "BOOLEAN", "RIGHT_PAREN", "NEWLINE", "STRING", "EOF"],
        )
        self.assertEqual(tokens[5].value, 12)
        self.assertEqual(tokens[9].value, True)
        self.assertEqual(tokens[12].value, "hi\nthere")

    def test_scans_every_required_operator_and_tracks_locations(self):
        tokens = Lexer("+ - * / == != < > <= >= , : { } ( )\r\nlet").scan_tokens()
        self.assertEqual(
            [token.kind for token in tokens],
            ["PLUS", "MINUS", "STAR", "SLASH", "EQUAL_EQUAL", "NOT_EQUAL", "LESS",
             "GREATER", "LESS_EQUAL", "GREATER_EQUAL", "COMMA", "COLON", "LEFT_BRACE",
             "RIGHT_BRACE", "LEFT_PAREN", "RIGHT_PAREN", "NEWLINE", "LET", "EOF"],
        )
        self.assertEqual((tokens[-2].line, tokens[-2].column), (2, 1))

    def test_reports_bad_character_and_unterminated_string_positions(self):
        for source, line, column in [("\n@", 2, 1), ('"unfinished', 1, 1)]:
            with self.subTest(source=source), self.assertRaises(SyntaxError) as caught:
                Lexer(source).scan_tokens()
            self.assertEqual((caught.exception.line, caught.exception.column), (line, column))


if __name__ == "__main__":
    unittest.main()
