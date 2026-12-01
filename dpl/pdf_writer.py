"""Lightweight pure-Python PDF 1.4 writer with zero external dependencies."""

from __future__ import annotations

import textwrap

# Page dimensions (US Letter in points: 8.5 x 11 inches)
PAGE_WIDTH = 612.0
PAGE_HEIGHT = 792.0
MARGIN_X = 54.0
MARGIN_TOP = 54.0
MARGIN_BOTTOM = 60.0
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN_X

# Map common Unicode punctuation to clean ASCII/WinAnsi equivalents for Helvetica Type 1
_UNICODE_REPLACEMENTS = {
    "\u2014": "--",  # em dash
    "\u2013": "-",   # en dash
    "\u2018": "'",   # left single quote
    "\u2019": "'",   # right single quote
    "\u201c": '"',   # left double quote
    "\u201d": '"',   # right double quote
    "\u2022": "*",   # bullet
    "\u2026": "...", # ellipsis
    "\u00a0": " ",   # nbsp
}


def _sanitize_pdf_text(text: str) -> str:
    """Normalize text for PDF Type 1 Helvetica (WinAnsi / ASCII safe)."""
    for src, dst in _UNICODE_REPLACEMENTS.items():
        text = text.replace(src, dst)
    # Keep printable Latin-1 / ASCII characters; replace anything else with '?'
    out_chars: list[str] = []
    for ch in text:
        code = ord(ch)
        if 32 <= code <= 126 or 160 <= code <= 255:
            out_chars.append(ch)
        elif ch in ("\n", "\r", "\t"):
            out_chars.append(" ")
        else:
            out_chars.append("?")
    return "".join(out_chars)


def _escape_pdf_string(text: str) -> str:
    """Escape a string literal for PDF `(...)` syntax."""
    clean = _sanitize_pdf_text(text)
    return clean.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class SimplePDFWriter:
    """Minimal multi-page PDF 1.4 document builder using built-in Type 1 Helvetica fonts."""

    def __init__(self, title: str = "", author: str = "") -> None:
        self.title = title
        self.author = author
        self._pages: list[list[str]] = []
        self._y: float = PAGE_HEIGHT - MARGIN_TOP
        self._new_page()

    def _new_page(self) -> None:
        self._pages.append([])
        self._y = PAGE_HEIGHT - MARGIN_TOP

    def _ensure_space(self, needed_height: float) -> None:
        if self._y - needed_height < MARGIN_BOTTOM:
            self._new_page()

    def _emit(self, command: str) -> None:
        self._pages[-1].append(command)

    def add_spacer(self, height: float = 10.0) -> None:
        self._y -= height
        if self._y < MARGIN_BOTTOM:
            self._new_page()

    def add_rule_line(self, gray: float = 0.8) -> None:
        self._ensure_space(10.0)
        y = self._y
        self._emit(
            f"q {gray:.2f} G 0.75 w {MARGIN_X:.2f} {y:.2f} m "
            f"{PAGE_WIDTH - MARGIN_X:.2f} {y:.2f} l S Q"
        )
        self._y -= 10.0

    def add_wrapped_text(
        self,
        text: str,
        *,
        font: str = "F1",
        size: float = 10.5,
        leading: float | None = None,
        indent: float = 0.0,
        rgb: tuple[float, float, float] = (0.12, 0.14, 0.18),
        space_after: float = 4.0,
    ) -> None:
        """Draw word-wrapped text, automatically paginating across pages."""
        line_height = leading if leading is not None else size * 1.38
        avail_width = max(CONTENT_WIDTH - indent, 100.0)
        # Approximate average character width for Helvetica (~0.52 * font size)
        max_chars = max(int(avail_width / (size * 0.52)), 20)

        sanitized = _sanitize_pdf_text(text)
        lines: list[str] = []
        for raw_para in sanitized.split("\n"):
            wrapped = textwrap.wrap(
                raw_para,
                width=max_chars,
                break_long_words=True,
                break_on_hyphens=True,
            )
            lines.extend(wrapped if wrapped else [""])

        r, g, b = rgb
        for line in lines:
            self._ensure_space(line_height)
            self._y -= size
            escaped = _escape_pdf_string(line)
            x = MARGIN_X + indent
            self._emit(
                f"BT /{font} {size:.2f} Tf {r:.3f} {g:.3f} {b:.3f} rg "
                f"1 0 0 1 {x:.2f} {self._y:.2f} Tm ({escaped}) Tj ET"
            )
            self._y -= (line_height - size)

        self._y -= space_after

    def add_heading(self, text: str, level: int = 1) -> None:
        if level == 1:
            self.add_wrapped_text(
                text,
                font="F2",
                size=19.0,
                leading=24.0,
                rgb=(0.08, 0.12, 0.22),
                space_after=6.0,
            )
        elif level == 2:
            self.add_spacer(6.0)
            self.add_wrapped_text(
                text,
                font="F2",
                size=13.0,
                leading=18.0,
                rgb=(0.10, 0.22, 0.42),
                space_after=4.0,
            )
        else:
            self.add_spacer(4.0)
            self.add_wrapped_text(
                text,
                font="F2",
                size=11.0,
                leading=15.0,
                rgb=(0.15, 0.18, 0.24),
                space_after=2.0,
            )

    def add_bullet(self, title: str, description: str) -> None:
        self.add_wrapped_text(
            f"- {title}: {description}",
            font="F1",
            size=10.0,
            leading=14.0,
            indent=12.0,
            space_after=3.0,
        )

    def build(self) -> bytes:
        """Assemble the complete PDF 1.4 byte stream with valid xref table."""
        total_pages = len(self._pages)

        # Add page footers to every page
        page_streams: list[bytes] = []
        for idx, commands in enumerate(self._pages, start=1):
            footer_text = _escape_pdf_string(f"Page {idx} of {total_pages}")
            footer_cmd = (
                f"BT /F1 8.50 Tf 0.45 0.48 0.54 rg "
                f"1 0 0 1 {PAGE_WIDTH - MARGIN_X - 58.0:.2f} 28.00 Tm ({footer_text}) Tj ET"
            )
            stream_str = "\n".join([*commands, footer_cmd]) + "\n"
            page_streams.append(stream_str.encode("latin-1"))

        # Object numbering:
        # 1: Catalog
        # 2: Pages
        # 3: Font F1 (Helvetica)
        # 4: Font F2 (Helvetica-Bold)
        # 5: Font F3 (Helvetica-Oblique)
        # 6: Info dict
        # For each page i (0-based):
        #   page_obj_id = 7 + 2*i
        #   content_obj_id = 7 + 2*i + 1
        objects: list[tuple[int, bytes]] = []

        page_obj_ids = [7 + 2 * i for i in range(total_pages)]
        kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)

        objects.append((1, b"<< /Type /Catalog /Pages 2 0 R >>"))
        objects.append(
            (2, f"<< /Type /Pages /Kids [ {kids_str} ] /Count {total_pages} >>".encode("ascii"))
        )
        objects.append((3, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"))
        objects.append((4, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"))
        objects.append((5, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>"))

        info_title = _escape_pdf_string(self.title or "DPL Document")
        info_author = _escape_pdf_string(self.author or "DPL")
        info_body = (
            f"<< /Title ({info_title}) /Author ({info_author}) "
            f"/Creator (DPL - Daniel Publishing Language) >>"
        ).encode("latin-1")
        objects.append((6, info_body))

        resources = b"<< /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >>"
        for i, stream_bytes in enumerate(page_streams):
            page_id = 7 + 2 * i
            content_id = page_id + 1
            page_dict = (
                f"<< /Type /Page /Parent 2 0 R "
                f"/MediaBox [0 0 {PAGE_WIDTH:.0f} {PAGE_HEIGHT:.0f}] "
                f"/Resources {resources.decode('ascii')} "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
            content_obj = (
                f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
                + stream_bytes
                + b"endstream"
            )
            objects.append((page_id, page_dict))
            objects.append((content_id, content_obj))

        # Serialize PDF with exact byte offsets
        chunks: list[bytes] = [b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"]
        offsets: dict[int, int] = {}
        current_offset = len(chunks[0])

        for obj_id, body in objects:
            offsets[obj_id] = current_offset
            entry = f"{obj_id} 0 obj\n".encode("ascii") + body + b"\nendobj\n"
            chunks.append(entry)
            current_offset += len(entry)

        xref_offset = current_offset
        num_objects = len(objects) + 1
        xref_lines = [f"xref\n0 {num_objects}\n", "0000000000 65535 f \n"]
        for obj_id in range(1, num_objects):
            xref_lines.append(f"{offsets[obj_id]:010d} 00000 n \n")
        chunks.append("".join(xref_lines).encode("ascii"))

        trailer = (
            f"trailer\n<< /Size {num_objects} /Root 1 0 R /Info 6 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
        chunks.append(trailer)

        return b"".join(chunks)
