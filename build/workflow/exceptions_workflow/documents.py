"""Splits Northwind's contracts, amendments and policy into the clauses that contract search returns."""

import csv
import io
import re
from collections.abc import Callable

from pypdf import PdfReader

from .models import Passage

# Supplier emails and invoices are left out on purpose: they are claims, not contract terms.
INDEXED = ("contract", "amendment", "policy")


class FileBusy(Exception):
    """Someone has the file open. Worth trying again."""


def pdf_text(data: bytes) -> str:
    return "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(data)).pages)


def split_clauses(document: str, text: str, doc_type: str, confidential: bool) -> list[Passage]:
    """One passage per numbered clause, plus one for whatever comes before clause 1."""
    parts = re.split(r"^(?=\d+\. [A-Z])", text, flags=re.MULTILINE)
    return [Passage(document=document, clause=part.splitlines()[0] if n else "Title and dates", text=part.strip(),
                    doc_type=doc_type, confidential=confidential)
            for n, part in enumerate(parts) if part.strip()]


def indexed_clauses(read: Callable[[str, str], bytes]) -> list[tuple[str, str, Passage]]:
    """Every clause that contract search may return, with its vendor and the group allowed to read it.

    `read` returns a file's contents, given the share's name and the path in it.
    """
    found = []
    for row in csv.DictReader(io.StringIO(read("ap-share", "document_manifest.csv").decode("utf-8"), newline="")):
        if row["doc_type"] in INDEXED:
            text = pdf_text(read(row["share"], row["path"]))
            found += [(row["vendor_id"], row["allowed_group"], p) for p in split_clauses(
                row["path"], text, row["doc_type"], row["confidentiality"] == "confidential")]
    return found
