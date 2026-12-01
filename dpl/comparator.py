"""Document comparator and compatibility conflict detector for DPL."""

from __future__ import annotations

from dataclasses import dataclass, field

from dpl.ast import Document
from dpl.glossary import label_for_rule


@dataclass(frozen=True)
class SetDiff:
    """Comparison of a single rule category between two documents."""

    shared: list[str]
    only_a: list[str]
    only_b: list[str]


@dataclass(frozen=True)
class Conflict:
    """A direct compatibility conflict between two documents."""

    rule: str
    kind: str  # "permit_vs_forbid" or "require_vs_forbid"
    message: str


@dataclass
class ComparisonResult:
    """Structured result of comparing two DPL documents."""

    doc_a: Document
    doc_b: Document
    permit: SetDiff
    require: SetDiff
    forbid: SetDiff
    conflicts: list[Conflict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def is_compatible(self) -> bool:
        return len(self.conflicts) == 0


def _rule_set(items) -> dict[str, str]:
    """Map lowercase canonical rule name -> original display name."""
    out: dict[str, str] = {}
    for item in items:
        key = item.name.lower()
        if key not in out:
            out[key] = item.name
    return out


def _diff_maps(map_a: dict[str, str], map_b: dict[str, str]) -> SetDiff:
    keys_a = set(map_a)
    keys_b = set(map_b)
    return SetDiff(
        shared=sorted(map_a[k] for k in keys_a & keys_b),
        only_a=sorted(map_a[k] for k in keys_a - keys_b),
        only_b=sorted(map_b[k] for k in keys_b - keys_a),
    )


def compare_documents(doc_a: Document, doc_b: Document) -> ComparisonResult:
    """Compare permissions, requirements, and prohibitions between two DPL documents."""
    pa, pb = _rule_set(doc_a.permit), _rule_set(doc_b.permit)
    ra, rb = _rule_set(doc_a.require), _rule_set(doc_b.require)
    fa, fb = _rule_set(doc_a.forbid), _rule_set(doc_b.forbid)

    permit_diff = _diff_maps(pa, pb)
    require_diff = _diff_maps(ra, rb)
    forbid_diff = _diff_maps(fa, fb)

    conflicts: list[Conflict] = []
    notes: list[str] = []

    name_a = f"{doc_a.title}" + (f" v{doc_a.version}" if doc_a.version else "")
    name_b = f"{doc_b.title}" + (f" v{doc_b.version}" if doc_b.version else "")

    # Direct conflicts: permitted in A, forbidden in B
    for key in sorted(set(pa) & set(fb)):
        rule = pa[key]
        conflicts.append(
            Conflict(
                rule=rule,
                kind="permit_vs_forbid",
                message=(
                    f"'{rule}' ({label_for_rule(rule)}) is PERMITTED by {name_a} "
                    f"but FORBIDDEN by {name_b}."
                ),
            )
        )

    # Direct conflicts: permitted in B, forbidden in A
    for key in sorted(set(pb) & set(fa)):
        rule = pb[key]
        conflicts.append(
            Conflict(
                rule=rule,
                kind="permit_vs_forbid",
                message=(
                    f"'{rule}' ({label_for_rule(rule)}) is FORBIDDEN by {name_a} "
                    f"but PERMITTED by {name_b}."
                ),
            )
        )

    # Direct conflicts: required in A, forbidden in B
    for key in sorted(set(ra) & set(fb)):
        rule = ra[key]
        conflicts.append(
            Conflict(
                rule=rule,
                kind="require_vs_forbid",
                message=(
                    f"'{rule}' ({label_for_rule(rule)}) is REQUIRED by {name_a} "
                    f"but FORBIDDEN by {name_b}."
                ),
            )
        )

    # Direct conflicts: required in B, forbidden in A
    for key in sorted(set(rb) & set(fa)):
        rule = rb[key]
        conflicts.append(
            Conflict(
                rule=rule,
                kind="require_vs_forbid",
                message=(
                    f"'{rule}' ({label_for_rule(rule)}) is FORBIDDEN by {name_a} "
                    f"but REQUIRED by {name_b}."
                ),
            )
        )

    # Additional obligation notes
    if require_diff.only_a:
        notes.append(
            f"{name_a} imposes extra obligation(s) not in {name_b}: "
            + ", ".join(require_diff.only_a)
            + "."
        )
    if require_diff.only_b:
        notes.append(
            f"{name_b} imposes extra obligation(s) not in {name_a}: "
            + ", ".join(require_diff.only_b)
            + "."
        )
    if forbid_diff.only_a:
        notes.append(
            f"{name_a} adds prohibition(s) not in {name_b}: "
            + ", ".join(forbid_diff.only_a)
            + "."
        )
    if forbid_diff.only_b:
        notes.append(
            f"{name_b} adds prohibition(s) not in {name_a}: "
            + ", ".join(forbid_diff.only_b)
            + "."
        )

    return ComparisonResult(
        doc_a=doc_a,
        doc_b=doc_b,
        permit=permit_diff,
        require=require_diff,
        forbid=forbid_diff,
        conflicts=conflicts,
        notes=notes,
    )


def format_comparison(result: ComparisonResult) -> str:
    """Format a `ComparisonResult` as a clear human-readable report."""
    name_a = result.doc_a.title + (f" v{result.doc_a.version}" if result.doc_a.version else "")
    name_b = result.doc_b.title + (f" v{result.doc_b.version}" if result.doc_b.version else "")

    lines: list[str] = [
        f"DPL Compare: {name_a}  vs  {name_b}",
        "=" * 64,
        "",
    ]

    def fmt_list(items: list[str]) -> str:
        return ", ".join(items) if items else "(none)"

    for heading, diff in (
        ("Permissions (permit)", result.permit),
        ("Requirements (require)", result.require),
        ("Prohibitions (forbid)", result.forbid),
    ):
        lines.append(heading)
        lines.append(f"  Shared:         {fmt_list(diff.shared)}")
        lines.append(f"  Only in A:      {fmt_list(diff.only_a)}")
        lines.append(f"  Only in B:      {fmt_list(diff.only_b)}")
        lines.append("")

    if result.conflicts:
        lines.append(f"Compatibility Conflicts ({len(result.conflicts)}):")
        for conflict in result.conflicts:
            lines.append(f"  [CONFLICT] {conflict.message}")
        lines.append("")
    else:
        lines.append("Compatibility Conflicts: None detected.")
        lines.append("")

    if result.notes:
        lines.append("Asymmetry Notes:")
        for note in result.notes:
            lines.append(f"  - {note}")
        lines.append("")

    verdict = (
        "COMPATIBLE (no direct rule contradictions found)"
        if result.is_compatible
        else f"CONFLICTS DETECTED ({len(result.conflicts)} direct rule contradiction(s))"
    )
    lines.append(f"Verdict: {verdict}")
    return "\n".join(lines)
