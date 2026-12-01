"""Comprehensive unit and CLI tests for DPL (Daniel Publishing Language)."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from dpl.cli import main as cli_main
from dpl.comparator import compare_documents, format_comparison
from dpl.compiler import compile_document, compile_html, compile_json, compile_markdown, compile_pdf
from dpl.explainer import explain_document
from dpl.lexer import DPLSyntaxError, tokenize
from dpl.parser import parse, parse_file
from dpl.validator import validate_document

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = REPO_ROOT / "examples"


class TestLexer(unittest.TestCase):
    def test_tokenize_basic_license_and_comments(self) -> None:
        src = """
        # hash comment
        // slash comment
        license "Test License" {
            version 6.7
            author "Achilles"
        }
        """
        tokens = tokenize(src)
        kinds_vals = [(t.kind, t.value) for t in tokens[:-1]]
        self.assertEqual(
            kinds_vals,
            [
                ("IDENT", "license"),
                ("STRING", "Test License"),
                ("LBRACE", "{"),
                ("IDENT", "version"),
                ("NUMBER", "6.7"),
                ("IDENT", "author"),
                ("STRING", "Achilles"),
                ("RBRACE", "}"),
            ],
        )
        self.assertEqual(tokens[-1].kind, "EOF")

    def test_tokenize_escapes_and_semver(self) -> None:
        src = 'document "Line 1\\n\\"Quoted\\"" { version 1.2.3 }'
        tokens = tokenize(src)
        self.assertEqual(tokens[1].value, 'Line 1\n"Quoted"')
        self.assertEqual(tokens[4].kind, "NUMBER")
        self.assertEqual(tokens[4].value, "1.2.3")

    def test_unterminated_string_raises(self) -> None:
        with self.assertRaises(DPLSyntaxError) as ctx:
            tokenize('license "Unclosed {')
        self.assertIn("Unterminated string", str(ctx.exception))

    def test_unexpected_char_raises(self) -> None:
        with self.assertRaises(DPLSyntaxError):
            tokenize('license "Bad" { @ }')


class TestParser(unittest.TestCase):
    def test_parse_license_policy_and_document(self) -> None:
        for kind in ("license", "policy", "document"):
            src = f"""
            {kind} "Sample {kind}" {{
                version 1.0
                author "Achilles"
                effective "2026-12-01"
                jurisdiction "International"
                spdx "SAMPLE-1.0"
                summary "Short summary."

                permit {{
                    use
                    modify "With attribution"
                }}
                require {{
                    attribution
                }}
                forbid {{
                    proprietary_derivatives
                }}
                clause "General" {{
                    "Paragraph one."
                    "Paragraph two."
                }}
                section "Extra" {{
                    "Section body."
                }}
            }}
            """
            doc = parse(src)
            self.assertEqual(doc.kind, kind)
            self.assertEqual(doc.title, f"Sample {kind}")
            self.assertEqual(doc.version, "1.0")
            self.assertEqual(doc.author, "Achilles")
            self.assertEqual(doc.effective, "2026-12-01")
            self.assertEqual(doc.jurisdiction, "International")
            self.assertEqual(doc.spdx, "SAMPLE-1.0")
            self.assertEqual(doc.summary, "Short summary.")
            self.assertEqual([r.name for r in doc.permit], ["use", "modify"])
            self.assertEqual(doc.permit[1].note, "With attribution")
            self.assertEqual([r.name for r in doc.require], ["attribution"])
            self.assertEqual([r.name for r in doc.forbid], ["proprietary_derivatives"])
            self.assertEqual(len(doc.clauses), 2)
            self.assertEqual(doc.clauses[0].kind, "clause")
            self.assertEqual(len(doc.clauses[0].paragraphs), 2)
            self.assertEqual(doc.clauses[1].kind, "section")

    def test_invalid_top_level_raises(self) -> None:
        with self.assertRaises(DPLSyntaxError):
            parse('contract "Oops" { version 1.0 }')

    def test_missing_closing_brace_raises(self) -> None:
        with self.assertRaises(DPLSyntaxError):
            parse('license "Oops" { version 1.0')


class TestValidator(unittest.TestCase):
    def test_all_examples_are_valid(self) -> None:
        for filename in ("dpl-6.7.dpl", "gpl3.dpl", "mit.dpl", "corporate_policy.dpl"):
            doc = parse_file(EXAMPLES_DIR / filename)
            result = validate_document(doc)
            self.assertTrue(result.is_valid, f"{filename} failed validation:\n{result.format()}")

    def test_detects_permit_forbid_contradiction(self) -> None:
        src = """
        license "Contradictory" {
            version 1.0
            author "Tester"
            permit { use distribute }
            forbid { distribute }
        }
        """
        result = validate_document(parse(src))
        self.assertFalse(result.is_valid)
        codes = [e.code for e in result.errors]
        self.assertIn("E005", codes)
        self.assertIn("distribute", result.format())

    def test_detects_require_forbid_contradiction(self) -> None:
        src = """
        policy "Broken Policy" {
            version 1.0
            author "Tester"
            require { audit_logging }
            forbid { audit_logging }
        }
        """
        result = validate_document(parse(src))
        self.assertFalse(result.is_valid)
        self.assertIn("E006", [e.code for e in result.errors])

    def test_detects_missing_required_metadata(self) -> None:
        src = """
        license "Incomplete" {
            permit { use }
        }
        """
        result = validate_document(parse(src))
        self.assertFalse(result.is_valid)
        msg = result.format()
        self.assertIn("version", msg)
        self.assertIn("author", msg)

    def test_detects_duplicates(self) -> None:
        src = """
        license "Dupes" {
            version 1.0
            version 2.0
            author "Tester"
            permit {
                use
                use
            }
        }
        """
        result = validate_document(parse(src))
        self.assertFalse(result.is_valid)
        codes = [e.code for e in result.errors]
        self.assertIn("E003", codes)
        self.assertIn("E004", codes)


class TestComparator(unittest.TestCase):
    def test_compare_dpl_and_gpl3(self) -> None:
        dpl_doc = parse_file(EXAMPLES_DIR / "dpl-6.7.dpl")
        gpl_doc = parse_file(EXAMPLES_DIR / "gpl3.dpl")
        res = compare_documents(dpl_doc, gpl_doc)
        self.assertTrue(res.is_compatible)
        self.assertIn("use", res.permit.shared)
        self.assertIn("patent_grant", res.permit.only_b)
        self.assertIn("source_disclosure", res.require.shared)
        self.assertIn("state_changes", res.require.only_b)
        report = format_comparison(res)
        self.assertIn("COMPATIBLE", report)

    def test_compare_dpl_and_mit_detects_conflict(self) -> None:
        dpl_doc = parse_file(EXAMPLES_DIR / "dpl-6.7.dpl")
        mit_doc = parse_file(EXAMPLES_DIR / "mit.dpl")
        res = compare_documents(dpl_doc, mit_doc)
        self.assertFalse(res.is_compatible)
        conflict_rules = [c.rule for c in res.conflicts]
        self.assertIn("proprietary_derivatives", conflict_rules)
        report = format_comparison(res)
        self.assertIn("CONFLICTS DETECTED", report)


class TestCompiler(unittest.TestCase):
    def setUp(self) -> None:
        self.doc = parse_file(EXAMPLES_DIR / "dpl-6.7.dpl")

    def test_compile_markdown(self) -> None:
        md = compile_markdown(self.doc)
        self.assertIn("# Daniel Public License", md)
        self.assertIn("## Permissions", md)
        self.assertIn("`source_disclosure`", md)
        self.assertIn("DISCLAIMER:", md)

    def test_compile_json(self) -> None:
        raw = compile_json(self.doc)
        data = json.loads(raw)
        self.assertEqual(data["schema"], "dpl/v1")
        self.assertEqual(data["kind"], "license")
        self.assertEqual(data["title"], "Daniel Public License")
        self.assertEqual(data["metadata"]["version"], "6.7")
        self.assertEqual(data["metadata"]["author"], "Achilles")
        perm_ids = [p["id"] for p in data["permissions"]]
        self.assertIn("use", perm_ids)
        req_ids = [r["id"] for r in data["requirements"]]
        self.assertIn("attribution", req_ids)
        forbid_ids = [f["id"] for f in data["prohibitions"]]
        self.assertIn("proprietary_derivatives", forbid_ids)
        self.assertIn("DISCLAIMER:", data["disclaimer"])

    def test_compile_html(self) -> None:
        html_out = compile_html(self.doc)
        self.assertIn("<!DOCTYPE html>", html_out)
        self.assertIn("<title>Daniel Public License</title>", html_out)
        self.assertIn("source_disclosure", html_out)
        self.assertIn("DISCLAIMER:", html_out)

    def test_compile_pdf_is_valid_pdf_1_4(self) -> None:
        pdf_bytes = compile_pdf(self.doc)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-1.4\n"))
        self.assertIn(b"/Type /Catalog", pdf_bytes)
        self.assertIn(b"/Type /Pages", pdf_bytes)
        self.assertIn(b"Daniel Public License", pdf_bytes)
        self.assertIn(b"xref\n", pdf_bytes)
        self.assertTrue(pdf_bytes.rstrip().endswith(b"%%EOF"))

    def test_compile_document_unsupported_format(self) -> None:
        with self.assertRaises(ValueError):
            compile_document(self.doc, "docx")


class TestExplainer(unittest.TestCase):
    def test_explain_document(self) -> None:
        doc = parse_file(EXAMPLES_DIR / "dpl-6.7.dpl")
        explanation = explain_document(doc)
        self.assertIn("DPL Explain Mode: Daniel Public License", explanation)
        self.assertIn("[PERMIT]", explanation)
        self.assertIn("[REQUIRE]", explanation)
        self.assertIn("[FORBID]", explanation)
        self.assertIn("Plain-English Summary:", explanation)
        self.assertIn("DISCLAIMER:", explanation)


class TestCLI(unittest.TestCase):
    def _run_cli(self, args: list[str]) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli_main(args)
        return code, out.getvalue(), err.getvalue()

    def test_cli_validate_valid_and_invalid(self) -> None:
        code, stdout, stderr = self._run_cli(["validate", str(EXAMPLES_DIR / "dpl-6.7.dpl")])
        self.assertEqual(code, 0)
        self.assertIn("OK:", stdout)
        self.assertEqual(stderr, "")

        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.dpl"
            bad.write_text(
                'license "Bad" { version 1.0 author "X" permit { use } forbid { use } }',
                encoding="utf-8",
            )
            code, stdout, stderr = self._run_cli(["validate", str(bad)])
            self.assertNotEqual(code, 0)
            self.assertIn("Contradiction", stderr)

    def test_cli_compile_all_formats_to_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = str(EXAMPLES_DIR / "dpl-6.7.dpl")
            for fmt, ext in (("markdown", "md"), ("json", "json"), ("html", "html"), ("pdf", "pdf")):
                out_file = Path(tmp) / f"out.{ext}"
                code, stdout, stderr = self._run_cli(
                    ["compile", src, "--format", fmt, "-o", str(out_file)]
                )
                self.assertEqual(code, 0, stderr)
                self.assertTrue(out_file.is_file())
                if fmt == "pdf":
                    self.assertTrue(out_file.read_bytes().startswith(b"%PDF-1.4\n"))
                elif fmt == "json":
                    parsed = json.loads(out_file.read_text(encoding="utf-8"))
                    self.assertEqual(parsed["title"], "Daniel Public License")

    def test_cli_compare(self) -> None:
        code, stdout, stderr = self._run_cli(
            ["compare", str(EXAMPLES_DIR / "dpl-6.7.dpl"), str(EXAMPLES_DIR / "gpl3.dpl")]
        )
        self.assertEqual(code, 0, stderr)
        self.assertIn("DPL Compare:", stdout)

    def test_cli_explain_both_forms(self) -> None:
        src = str(EXAMPLES_DIR / "dpl-6.7.dpl")
        code1, out1, err1 = self._run_cli([src, "--explain"])
        code2, out2, err2 = self._run_cli(["explain", src])
        self.assertEqual(code1, 0, err1)
        self.assertEqual(code2, 0, err2)
        self.assertEqual(out1, out2)
        self.assertIn("DPL Explain Mode: Daniel Public License", out1)


if __name__ == "__main__":
    unittest.main()
