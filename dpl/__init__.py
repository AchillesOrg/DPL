"""DPL (Daniel Publishing Language) — declarative DSL for legal, licence, and policy documents."""

from dpl.ast import Clause, Document, MetadataEntry, RuleItem, SourceSpan
from dpl.comparator import ComparisonResult, compare_documents, format_comparison
from dpl.compiler import compile_document, compile_html, compile_json, compile_markdown, compile_pdf
from dpl.explainer import explain_document
from dpl.lexer import DPLSyntaxError, Token, tokenize
from dpl.parser import parse, parse_file
from dpl.validator import Diagnostic, ValidationResult, validate_document

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "Clause",
    "ComparisonResult",
    "Diagnostic",
    "DPLSyntaxError",
    "Document",
    "MetadataEntry",
    "RuleItem",
    "SourceSpan",
    "Token",
    "ValidationResult",
    "compare_documents",
    "compile_document",
    "compile_html",
    "compile_json",
    "compile_markdown",
    "compile_pdf",
    "explain_document",
    "format_comparison",
    "parse",
    "parse_file",
    "tokenize",
    "validate_document",
]
