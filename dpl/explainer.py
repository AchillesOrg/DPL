"""Offline Explain Mode for DPL (Daniel Publishing Language)."""

from __future__ import annotations

from dpl.ast import Document
from dpl.glossary import LEGAL_DISCLAIMER, describe_rule, humanize_identifier, label_for_rule


def explain_document(doc: Document) -> str:
    """Explain a parsed DPL document line-by-line in plain English (100% offline)."""
    lines: list[str] = [
        f"DPL Explain Mode: {doc.title}",
        "=" * 64,
        "",
        f"Line {doc.span.line:>3}: Declares a {doc.kind} titled '{doc.title}'.",
    ]

    # Metadata entries
    if doc.metadata_entries:
        lines.append("")
        lines.append("Metadata:")
        for entry in doc.metadata_entries:
            field_label = humanize_identifier(entry.key)
            lines.append(
                f"  Line {entry.span.line:>3}: Sets {field_label} to '{entry.value}'."
            )

    # Permissions
    if doc.permit:
        lines.append("")
        lines.append("What is PERMITTED (granted rights):")
        for item in doc.permit:
            label = label_for_rule(item.name)
            desc = describe_rule("permit", item.name, item.note)
            lines.append(f"  Line {item.span.line:>3}: [PERMIT] {label} ({item.name}) -> {desc}")

    # Requirements
    if doc.require:
        lines.append("")
        lines.append("What is REQUIRED (obligations & conditions):")
        for item in doc.require:
            label = label_for_rule(item.name)
            desc = describe_rule("require", item.name, item.note)
            lines.append(f"  Line {item.span.line:>3}: [REQUIRE] {label} ({item.name}) -> {desc}")

    # Prohibitions
    if doc.forbid:
        lines.append("")
        lines.append("What is FORBIDDEN (prohibitions & limitations):")
        for item in doc.forbid:
            label = label_for_rule(item.name)
            desc = describe_rule("forbid", item.name, item.note)
            lines.append(f"  Line {item.span.line:>3}: [FORBID] {label} ({item.name}) -> {desc}")

    # Custom clauses / sections
    if doc.clauses:
        lines.append("")
        lines.append("Additional Clauses & Sections:")
        for clause in doc.clauses:
            preview = clause.paragraphs[0] if clause.paragraphs else ""
            if len(preview) > 120:
                preview = preview[:117] + "..."
            para_word = "paragraph" if len(clause.paragraphs) == 1 else "paragraphs"
            lines.append(
                f"  Line {clause.span.line:>3}: [{clause.kind.upper()}] '{clause.title}' "
                f"({len(clause.paragraphs)} {para_word}) -> {preview}"
            )

    # Plain-English summary
    lines.append("")
    lines.append("Plain-English Summary:")
    version_part = f" (version {doc.version})" if doc.version else ""
    author_part = f" by {doc.author}" if doc.author else ""
    lines.append(
        f"  '{doc.title}'{version_part}{author_part} is a {doc.kind} that grants "
        f"{len(doc.permit)} permission(s), imposes {len(doc.require)} requirement(s), "
        f"and sets {len(doc.forbid)} prohibition(s)"
        + (f", plus {len(doc.clauses)} custom clause(s)." if doc.clauses else ".")
    )
    lines.append("")
    lines.append(LEGAL_DISCLAIMER)
    return "\n".join(lines)
