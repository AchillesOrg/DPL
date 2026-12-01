"""Recursive-descent parser for DPL (Daniel Publishing Language)."""

from __future__ import annotations

from pathlib import Path

from dpl.ast import Clause, Document, MetadataEntry, RuleItem, SourceSpan
from dpl.lexer import DPLSyntaxError, Token, tokenize

TOP_LEVEL_KINDS = frozenset({"license", "policy", "document"})
RULE_BLOCK_KINDS = frozenset({"permit", "require", "forbid"})
CLAUSE_BLOCK_KINDS = frozenset({"clause", "section"})


class _Parser:
    def __init__(self, tokens: list[Token], source: str | None = None) -> None:
        self.tokens = tokens
        self.source = source
        self.index = 0

    def current(self) -> Token:
        return self.tokens[self.index]

    def peek(self, offset: int = 1) -> Token:
        idx = self.index + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[idx]

    def advance(self) -> Token:
        tok = self.tokens[self.index]
        if self.index < len(self.tokens) - 1:
            self.index += 1
        return tok

    def expect(self, kind: str, description: str | None = None) -> Token:
        tok = self.current()
        if tok.kind != kind:
            expected = description or kind
            found = tok.value if tok.value else tok.kind
            raise DPLSyntaxError(
                f"Expected {expected}, found {found!r}",
                tok.line,
                tok.col,
                self.source,
            )
        return self.advance()

    def parse_document(self) -> Document:
        tok = self.current()
        if tok.kind != "IDENT" or tok.value not in TOP_LEVEL_KINDS:
            allowed = ", ".join(sorted(TOP_LEVEL_KINDS))
            raise DPLSyntaxError(
                f"Expected top-level declaration ({allowed}), found {tok.value or tok.kind!r}",
                tok.line,
                tok.col,
                self.source,
            )
        kind_tok = self.advance()
        title_tok = self.expect("STRING", "quoted document title")
        self.expect("LBRACE", "'{'")

        doc = Document(
            kind=kind_tok.value,
            title=title_tok.value,
            span=SourceSpan(kind_tok.line, kind_tok.col),
            source_path=self.source,
        )

        while self.current().kind != "RBRACE":
            if self.current().kind == "EOF":
                raise DPLSyntaxError(
                    f"Unterminated {doc.kind} block (missing '}}')",
                    self.current().line,
                    self.current().col,
                    self.source,
                )
            self._parse_body_item(doc)

        self.expect("RBRACE", "'}'")

        if self.current().kind != "EOF":
            extra = self.current()
            raise DPLSyntaxError(
                f"Unexpected token {extra.value!r} after top-level block",
                extra.line,
                extra.col,
                self.source,
            )

        return doc

    def _parse_body_item(self, doc: Document) -> None:
        tok = self.current()
        if tok.kind != "IDENT":
            raise DPLSyntaxError(
                f"Expected metadata key or block name, found {tok.value or tok.kind!r}",
                tok.line,
                tok.col,
                self.source,
            )

        keyword = tok.value

        if keyword in RULE_BLOCK_KINDS:
            self.advance()
            items = self._parse_rule_block(keyword)
            if keyword == "permit":
                doc.permit.extend(items)
            elif keyword == "require":
                doc.require.extend(items)
            else:
                doc.forbid.extend(items)
            return

        if keyword in CLAUSE_BLOCK_KINDS:
            self.advance()
            clause = self._parse_clause_block(keyword, SourceSpan(tok.line, tok.col))
            doc.clauses.append(clause)
            return

        # Metadata key-value entry
        key_tok = self.advance()
        val_tok = self.current()
        if val_tok.kind not in ("STRING", "NUMBER", "IDENT"):
            raise DPLSyntaxError(
                f"Expected value for metadata '{key_tok.value}', found {val_tok.value or val_tok.kind!r}",
                val_tok.line,
                val_tok.col,
                self.source,
            )
        self.advance()
        doc.metadata_entries.append(
            MetadataEntry(
                key=key_tok.value,
                value=val_tok.value,
                span=SourceSpan(key_tok.line, key_tok.col),
            )
        )

    def _parse_rule_block(self, block_name: str) -> list[RuleItem]:
        self.expect("LBRACE", f"'{{' after '{block_name}'")
        items: list[RuleItem] = []

        while self.current().kind != "RBRACE":
            tok = self.current()
            if tok.kind == "EOF":
                raise DPLSyntaxError(
                    f"Unterminated '{block_name}' block (missing '}}')",
                    tok.line,
                    tok.col,
                    self.source,
                )
            if tok.kind == "COMMA":
                self.advance()
                continue
            if tok.kind not in ("IDENT", "STRING"):
                raise DPLSyntaxError(
                    f"Expected rule identifier inside '{block_name}' block, found {tok.value or tok.kind!r}",
                    tok.line,
                    tok.col,
                    self.source,
                )
            rule_tok = self.advance()
            note: str | None = None
            # Optional inline description string on the same line
            if self.current().kind == "STRING" and self.current().line == rule_tok.line:
                note = self.advance().value
            items.append(
                RuleItem(
                    name=rule_tok.value,
                    span=SourceSpan(rule_tok.line, rule_tok.col),
                    note=note,
                )
            )
            if self.current().kind == "COMMA":
                self.advance()

        self.expect("RBRACE", "'}'")
        return items

    def _parse_clause_block(self, kind: str, span: SourceSpan) -> Clause:
        title_tok = self.expect("STRING", f"quoted title after '{kind}'")
        self.expect("LBRACE", f"'{{' after {kind} title")
        paragraphs: list[str] = []

        while self.current().kind != "RBRACE":
            tok = self.current()
            if tok.kind == "EOF":
                raise DPLSyntaxError(
                    f"Unterminated '{kind}' block '{title_tok.value}' (missing '}}')",
                    tok.line,
                    tok.col,
                    self.source,
                )
            if tok.kind == "COMMA":
                self.advance()
                continue
            if tok.kind != "STRING":
                raise DPLSyntaxError(
                    f"Expected quoted paragraph inside '{kind}' block, found {tok.value or tok.kind!r}",
                    tok.line,
                    tok.col,
                    self.source,
                )
            paragraphs.append(self.advance().value)
            if self.current().kind == "COMMA":
                self.advance()

        self.expect("RBRACE", "'}'")
        return Clause(kind=kind, title=title_tok.value, paragraphs=paragraphs, span=span)


def parse(text: str, source: str | None = None) -> Document:
    """Parse DPL source text into a `Document` AST."""
    tokens = tokenize(text, source=source)
    return _Parser(tokens, source=source).parse_document()


def parse_file(path: str | Path) -> Document:
    """Read and parse a `.dpl` file from disk."""
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8")
    return parse(text, source=str(file_path))
