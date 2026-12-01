"""Semantic validator for DPL (Daniel Publishing Language) documents."""

from __future__ import annotations

from dataclasses import dataclass, field

from dpl.ast import Document, RuleItem

REQUIRED_METADATA = ("version", "author")


@dataclass(frozen=True)
class Diagnostic:
    """A validation error or warning with optional source location."""

    severity: str  # "error" or "warning"
    code: str
    message: str
    line: int | None = None
    col: int | None = None

    def format(self, source: str | None = None) -> str:
        loc = ""
        if self.line is not None:
            prefix = f"{source}:" if source else "line "
            loc = f"{prefix}{self.line}:{self.col} " if source else f"line {self.line}, col {self.col}: "
        return f"[{self.severity.upper()} {self.code}] {loc}{self.message}"


@dataclass
class ValidationResult:
    """Result of validating a `Document`."""

    diagnostics: list[Diagnostic] = field(default_factory=list)
    source: str | None = None

    @property
    def errors(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "error"]

    @property
    def warnings(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "warning"]

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    def format(self) -> str:
        if not self.diagnostics:
            label = self.source or "document"
            return f"OK: {label} is valid."
        lines = [d.format(self.source) for d in self.diagnostics]
        if self.is_valid:
            lines.append(f"OK (with {len(self.warnings)} warning(s)).")
        else:
            lines.append(
                f"FAILED: {len(self.errors)} error(s), {len(self.warnings)} warning(s)."
            )
        return "\n".join(lines)


def _check_duplicates(
    items: list[RuleItem],
    block_name: str,
    diagnostics: list[Diagnostic],
) -> dict[str, RuleItem]:
    seen: dict[str, RuleItem] = {}
    for item in items:
        key = item.name.lower()
        if key in seen:
            first = seen[key]
            diagnostics.append(
                Diagnostic(
                    severity="error",
                    code="E004",
                    message=(
                        f"Duplicate entry '{item.name}' in '{block_name}' block "
                        f"(first declared on line {first.span.line})."
                    ),
                    line=item.span.line,
                    col=item.span.col,
                )
            )
        else:
            seen[key] = item
    return seen


def validate_document(doc: Document) -> ValidationResult:
    """Validate a parsed `Document` for metadata completeness, duplicates, and contradictions."""
    diagnostics: list[Diagnostic] = []

    # 1. Title check
    if not doc.title.strip():
        diagnostics.append(
            Diagnostic(
                severity="error",
                code="E001",
                message=f"The {doc.kind} title must not be empty.",
                line=doc.span.line,
                col=doc.span.col,
            )
        )

    # 2. Metadata duplicate and required checks
    seen_meta: dict[str, int] = {}
    for entry in doc.metadata_entries:
        key = entry.key.lower()
        if key in seen_meta:
            diagnostics.append(
                Diagnostic(
                    severity="error",
                    code="E003",
                    message=(
                        f"Duplicate metadata key '{entry.key}' "
                        f"(first declared on line {seen_meta[key]})."
                    ),
                    line=entry.span.line,
                    col=entry.span.col,
                )
            )
        else:
            seen_meta[key] = entry.span.line

        if not entry.value.strip():
            diagnostics.append(
                Diagnostic(
                    severity="error",
                    code="E002",
                    message=f"Metadata key '{entry.key}' must have a non-empty value.",
                    line=entry.span.line,
                    col=entry.span.col,
                )
            )

    for req_key in REQUIRED_METADATA:
        if req_key not in seen_meta:
            diagnostics.append(
                Diagnostic(
                    severity="error",
                    code="E002",
                    message=f"Missing required metadata '{req_key}' in {doc.kind} '{doc.title}'.",
                    line=doc.span.line,
                    col=doc.span.col,
                )
            )

    # 3. Duplicate entries within each rule block
    permit_map = _check_duplicates(doc.permit, "permit", diagnostics)
    require_map = _check_duplicates(doc.require, "require", diagnostics)
    forbid_map = _check_duplicates(doc.forbid, "forbid", diagnostics)

    # 4. Contradictions: permit vs forbid
    for key, forbid_item in forbid_map.items():
        if key in permit_map:
            permit_item = permit_map[key]
            diagnostics.append(
                Diagnostic(
                    severity="error",
                    code="E005",
                    message=(
                        f"Contradiction: '{forbid_item.name}' is both permitted "
                        f"(line {permit_item.span.line}) and forbidden (line {forbid_item.span.line})."
                    ),
                    line=forbid_item.span.line,
                    col=forbid_item.span.col,
                )
            )

    # 5. Contradictions: require vs forbid
    for key, forbid_item in forbid_map.items():
        if key in require_map:
            req_item = require_map[key]
            diagnostics.append(
                Diagnostic(
                    severity="error",
                    code="E006",
                    message=(
                        f"Contradiction: '{forbid_item.name}' is both required "
                        f"(line {req_item.span.line}) and forbidden (line {forbid_item.span.line})."
                    ),
                    line=forbid_item.span.line,
                    col=forbid_item.span.col,
                )
            )

    # 6. Clause / section checks
    for clause in doc.clauses:
        if not clause.title.strip():
            diagnostics.append(
                Diagnostic(
                    severity="error",
                    code="E007",
                    message=f"Empty title in '{clause.kind}' block.",
                    line=clause.span.line,
                    col=clause.span.col,
                )
            )
        if not clause.paragraphs:
            diagnostics.append(
                Diagnostic(
                    severity="error",
                    code="E007",
                    message=f"'{clause.kind}' '{clause.title}' must contain at least one paragraph.",
                    line=clause.span.line,
                    col=clause.span.col,
                )
            )

    # 7. Warning if document has no rules and no clauses
    if not (doc.permit or doc.require or doc.forbid or doc.clauses):
        diagnostics.append(
            Diagnostic(
                severity="warning",
                code="W001",
                message=f"{doc.kind.capitalize()} '{doc.title}' defines no rules or clauses.",
                line=doc.span.line,
                col=doc.span.col,
            )
        )

    return ValidationResult(diagnostics=diagnostics, source=doc.source_path)
