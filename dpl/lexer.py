"""Lexer (tokenizer) for DPL (Daniel Publishing Language)."""

from __future__ import annotations

from dataclasses import dataclass


class DPLSyntaxError(SyntaxError):
    """Raised when a `.dpl` source file contains invalid syntax."""

    def __init__(self, message: str, line: int, col: int, source: str | None = None) -> None:
        self.message = message
        self.line = line
        self.col = col
        self.source = source
        location = f"{source}:{line}:{col}" if source else f"line {line}, col {col}"
        super().__init__(f"{location}: {message}")


@dataclass(frozen=True)
class Token:
    """A single lexical token with its source position."""

    kind: str  # IDENT, STRING, NUMBER, LBRACE, RBRACE, COMMA, EOF
    value: str
    line: int
    col: int


_ESCAPE_MAP = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    '"': '"',
    "\\": "\\",
}


def tokenize(text: str, source: str | None = None) -> list[Token]:
    """Convert DPL source text into a list of tokens ending with EOF."""
    tokens: list[Token] = []
    pos = 0
    length = len(text)
    line = 1
    col = 1

    while pos < length:
        ch = text[pos]

        # Whitespace
        if ch in (" ", "\t", "\r"):
            pos += 1
            col += 1
            continue
        if ch == "\n":
            pos += 1
            line += 1
            col = 1
            continue

        # Comments: # ... or // ...
        if ch == "#" or (ch == "/" and pos + 1 < length and text[pos + 1] == "/"):
            while pos < length and text[pos] != "\n":
                pos += 1
                col += 1
            continue

        # Punctuation
        if ch == "{":
            tokens.append(Token("LBRACE", "{", line, col))
            pos += 1
            col += 1
            continue
        if ch == "}":
            tokens.append(Token("RBRACE", "}", line, col))
            pos += 1
            col += 1
            continue
        if ch == ",":
            tokens.append(Token("COMMA", ",", line, col))
            pos += 1
            col += 1
            continue

        # Quoted strings
        if ch == '"':
            start_line, start_col = line, col
            pos += 1
            col += 1
            chars: list[str] = []
            closed = False
            while pos < length:
                c = text[pos]
                if c == '"':
                    pos += 1
                    col += 1
                    closed = True
                    break
                if c == "\\":
                    pos += 1
                    col += 1
                    if pos >= length:
                        raise DPLSyntaxError("Unterminated escape sequence in string", line, col, source)
                    esc = text[pos]
                    if esc in _ESCAPE_MAP:
                        chars.append(_ESCAPE_MAP[esc])
                    else:
                        chars.append(esc)
                    pos += 1
                    col += 1
                    continue
                if c == "\n":
                    chars.append("\n")
                    pos += 1
                    line += 1
                    col = 1
                    continue
                chars.append(c)
                pos += 1
                col += 1
            if not closed:
                raise DPLSyntaxError("Unterminated string literal", start_line, start_col, source)
            tokens.append(Token("STRING", "".join(chars), start_line, start_col))
            continue

        # Numbers / version literals (e.g. 6.7, 3.0, 1.2.3)
        if ch.isdigit():
            start_line, start_col = line, col
            start = pos
            while pos < length and (text[pos].isdigit() or text[pos] == "."):
                pos += 1
                col += 1
            raw = text[start:pos]
            if raw.endswith(".") or ".." in raw:
                raise DPLSyntaxError(f"Invalid numeric literal '{raw}'", start_line, start_col, source)
            tokens.append(Token("NUMBER", raw, start_line, start_col))
            continue

        # Identifiers (letters, underscores, digits, hyphens)
        if ch.isalpha() or ch == "_":
            start_line, start_col = line, col
            start = pos
            while pos < length and (text[pos].isalnum() or text[pos] in ("_", "-")):
                pos += 1
                col += 1
            tokens.append(Token("IDENT", text[start:pos], start_line, start_col))
            continue

        raise DPLSyntaxError(f"Unexpected character {ch!r}", line, col, source)

    tokens.append(Token("EOF", "", line, col))
    return tokens
