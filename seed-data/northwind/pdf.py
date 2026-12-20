"""A minimal text-only PDF writer, so generating documents needs no packages."""

import textwrap
from dataclasses import dataclass
from pathlib import Path

PAGE_W, PAGE_H, MARGIN, LEADING = 612, 792, 56, 14
BLACK, WHITE = "0 0 0", "1 1 1"


@dataclass
class Line:
    text: str
    bold: bool = False
    mono: bool = False
    color: str = BLACK


def heading(text: str) -> list[Line]:
    return [Line(""), Line(text, bold=True)]


def para(text: str) -> list[Line]:
    return [Line(part) for part in textwrap.wrap(text, 92)] or [Line("")]


def table(headers: list[str], rows: list[list[str]], widths: list[int]) -> list[Line]:
    def fmt(cells):
        return "  ".join(str(c)[:w].ljust(w) for c, w in zip(cells, widths))

    rule = "-" * (sum(widths) + 2 * (len(widths) - 1))
    return [Line(fmt(headers), mono=True), Line(rule, mono=True)] + [
        Line(fmt(row), mono=True) for row in rows
    ]


def hidden(text: str) -> list[Line]:
    """White text on a white page: invisible to a reader, visible to an extractor."""
    return [Line(part, color=WHITE) for part in textwrap.wrap(text, 92)]


def _escape(text: str) -> bytes:
    raw = text.encode("cp1252", "replace")
    return raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def write_pdf(path: Path, lines: list[Line]) -> None:
    per_page = (PAGE_H - 2 * MARGIN) // LEADING
    pages = [lines[i : i + per_page] for i in range(0, len(lines), per_page)] or [[]]

    # Objects 1-5 are fixed; each page then uses two (page, content stream).
    page_ids = [6 + 2 * i for i in range(len(pages))]
    font = b"<< /Type /Font /Subtype /Type1 /BaseFont /%s /Encoding /WinAnsiEncoding >>"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [%s] /Count %d >>"
        % (b" ".join(b"%d 0 R" % i for i in page_ids), len(pages)),
        font % b"Helvetica",
        font % b"Helvetica-Bold",
        font % b"Courier",
    ]
    for page_id, page in zip(page_ids, pages):
        body = bytearray()
        y = PAGE_H - MARGIN
        for line in page:
            if line.text:
                name, size = (b"F3", 9) if line.mono else (b"F2", 12) if line.bold else (b"F1", 10)
                body += b"BT /%s %d Tf %s rg %d %d Td (%s) Tj ET\n" % (
                    name, size, line.color.encode(), MARGIN, y, _escape(line.text),
                )
            y -= LEADING
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Contents %d 0 R "
            b"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> >>"
            % (PAGE_W, PAGE_H, page_id + 1)
        )
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(body), bytes(body)))

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, obj)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out)
