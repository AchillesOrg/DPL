"""AST dataclasses for DPL (Daniel Publishing Language)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SourceSpan:
    """1-based line and column location in a `.dpl` source file."""

    line: int
    col: int


@dataclass(frozen=True)
class MetadataEntry:
    """A metadata key-value declaration (e.g. `version 6.7`, `author "Achilles"`)."""

    key: str
    value: str
    span: SourceSpan


@dataclass(frozen=True)
class RuleItem:
    """A single permission, requirement, or prohibition entry."""

    name: str
    span: SourceSpan
    note: str | None = None


@dataclass(frozen=True)
class Clause:
    """A custom `clause` or `section` block with one or more paragraphs."""

    kind: str  # "clause" or "section"
    title: str
    paragraphs: list[str]
    span: SourceSpan


@dataclass
class Document:
    """Root AST node representing a parsed `.dpl` document."""

    kind: str  # "license", "policy", or "document"
    title: str
    span: SourceSpan
    metadata_entries: list[MetadataEntry] = field(default_factory=list)
    permit: list[RuleItem] = field(default_factory=list)
    require: list[RuleItem] = field(default_factory=list)
    forbid: list[RuleItem] = field(default_factory=list)
    clauses: list[Clause] = field(default_factory=list)
    source_path: str | None = None

    @property
    def metadata(self) -> dict[str, str]:
        """Return metadata as a dict (first occurrence preserved for stability)."""
        result: dict[str, str] = {}
        for entry in self.metadata_entries:
            if entry.key not in result:
                result[entry.key] = entry.value
        return result

    @property
    def version(self) -> str | None:
        return self.metadata.get("version")

    @property
    def author(self) -> str | None:
        return self.metadata.get("author")

    @property
    def effective(self) -> str | None:
        return self.metadata.get("effective")

    @property
    def jurisdiction(self) -> str | None:
        return self.metadata.get("jurisdiction")

    @property
    def spdx(self) -> str | None:
        return self.metadata.get("spdx")

    @property
    def summary(self) -> str | None:
        return self.metadata.get("summary")
