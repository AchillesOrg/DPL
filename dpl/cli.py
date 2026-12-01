"""Command-line interface for DPL (Daniel Publishing Language)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from dpl import __version__
from dpl.comparator import compare_documents, format_comparison
from dpl.compiler import SUPPORTED_FORMATS, compile_document
from dpl.explainer import explain_document
from dpl.lexer import DPLSyntaxError
from dpl.parser import parse_file
from dpl.validator import validate_document


def _load_or_error(path_str: str):
    path = Path(path_str)
    if not path.is_file():
        print(f"Error: file not found: {path_str}", file=sys.stderr)
        return None
    try:
        return parse_file(path)
    except DPLSyntaxError as exc:
        print(f"Syntax error: {exc}", file=sys.stderr)
        return None


def _cmd_compile(args: argparse.Namespace) -> int:
    doc = _load_or_error(args.file)
    if doc is None:
        return 1

    validation = validate_document(doc)
    if not validation.is_valid:
        print(validation.format(), file=sys.stderr)
        return 1

    output = compile_document(doc, args.format)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(output, bytes):
            out_path.write_bytes(output)
        else:
            out_path.write_text(output, encoding="utf-8")
        print(f"Wrote {args.format} output to {out_path}")
    else:
        if isinstance(output, bytes):
            sys.stdout.buffer.write(output)
            sys.stdout.buffer.flush()
        else:
            sys.stdout.write(output)
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    doc = _load_or_error(args.file)
    if doc is None:
        return 1

    result = validate_document(doc)
    stream = sys.stdout if result.is_valid else sys.stderr
    print(result.format(), file=stream)
    return 0 if result.is_valid else 1


def _cmd_compare(args: argparse.Namespace) -> int:
    doc_a = _load_or_error(args.file_a)
    if doc_a is None:
        return 1
    doc_b = _load_or_error(args.file_b)
    if doc_b is None:
        return 1

    result = compare_documents(doc_a, doc_b)
    print(format_comparison(result))
    return 0


def _cmd_explain(args: argparse.Namespace) -> int:
    doc = _load_or_error(args.file)
    if doc is None:
        return 1

    print(explain_document(doc))
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dpl",
        description="DPL (Daniel Publishing Language) — declarative DSL for legal, licence, and policy documents.",
    )
    parser.add_argument(
        "-V", "--version", action="version", version=f"dpl {__version__}"
    )

    subparsers = parser.add_subparsers(dest="command")

    p_compile = subparsers.add_parser(
        "compile",
        help="Compile a .dpl file into markdown, json, html, or pdf.",
    )
    p_compile.add_argument("file", help="Path to the .dpl source file")
    p_compile.add_argument(
        "--format",
        "-f",
        required=True,
        choices=SUPPORTED_FORMATS,
        help="Output format (markdown, json, html, pdf)",
    )
    p_compile.add_argument(
        "-o",
        "--output",
        help="Destination file path (defaults to stdout)",
    )
    p_compile.set_defaults(func=_cmd_compile)

    p_validate = subparsers.add_parser(
        "validate",
        help="Validate a .dpl file for contradictions, duplicates, and missing metadata.",
    )
    p_validate.add_argument("file", help="Path to the .dpl source file")
    p_validate.set_defaults(func=_cmd_validate)

    p_compare = subparsers.add_parser(
        "compare",
        help="Compare two .dpl files and flag compatibility conflicts.",
    )
    p_compare.add_argument("file_a", help="First .dpl file")
    p_compare.add_argument("file_b", help="Second .dpl file")
    p_compare.set_defaults(func=_cmd_compare)

    p_explain = subparsers.add_parser(
        "explain",
        help="Explain a .dpl file line-by-line in plain English (offline Explain Mode).",
    )
    p_explain.add_argument("file", help="Path to the .dpl source file")
    p_explain.set_defaults(func=_cmd_explain)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)

    # Support signature Achilles shorthand:
    #   dpl <file.dpl> --explain
    #   dpl --explain <file.dpl>
    if "--explain" in raw_args:
        remaining = [a for a in raw_args if a != "--explain"]
        if len(remaining) == 1 and not remaining[0].startswith("-"):
            raw_args = ["explain", remaining[0]]
        elif len(remaining) == 2 and remaining[0] == "explain":
            raw_args = remaining

    parser = _build_parser()
    if not raw_args:
        parser.print_help()
        return 0

    args = parser.parse_args(raw_args)
    if not hasattr(args, "func"):
        parser.print_help()
        return 1

    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
