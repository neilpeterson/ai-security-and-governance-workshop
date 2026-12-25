"""The file share, the invoice reader and contract search, as local stand-ins.

The Azure versions of each are in azure.py and have the same methods.
"""

import asyncio
import csv
import io
import math
import os
import re
from collections import Counter
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

from pypdf import PdfReader

from .models import InvoiceFields, InvoiceLine, Passage

# Supplier emails and invoices are left out on purpose: they are claims, not contract terms.
INDEXED = ("contract", "amendment", "policy")


class FileBusy(Exception):
    """Someone has the file open. Worth trying again."""


class LocalShare:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def _path(self, path: str) -> Path:
        full = (self.root / path).resolve()
        if not full.is_relative_to(self.root):
            raise ValueError("path is outside the share")
        return full

    async def read(self, path: str) -> bytes:
        return await asyncio.to_thread(self._path(path).read_bytes)

    async def update(self, path: str, change: Callable[[bytes], bytes]) -> None:
        full = self._path(path)
        new = full.with_name(f".{full.name}.new")
        try:
            new.write_bytes(change(full.read_bytes()))
            os.replace(new, full)
        except PermissionError as error:
            raise FileBusy(path) from error


def pdf_text(data: bytes) -> str:
    return "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(data)).pages)


class TextInvoiceReader:
    """Reads the seed data's invoice layout from its text layer. A stand-in with no model."""

    HEADER = {"invoice_number": "Invoice number", "po_number": "Purchase order", "vendor_id": "Vendor ID"}
    LINE = re.compile(r"^(\S+)\s{2,}.*?\s{2,}(\d+)\s+([\d,]+\.\d\d)\s+([\d,]+\.\d\d)\s*$")
    TOTAL = re.compile(r"^Total due \(USD\): ([\d,]+\.\d\d)$")
    FURNITURE = re.compile(r"^(INVOICE|Invoice date: .*|Bill to: .*|Item\s+Description\s.*|-+|Payment terms: .*|)$")

    async def read(self, pdf: bytes) -> InvoiceFields:
        fields, lines, total, other = {}, [], None, []
        labels = {label: name for name, label in self.HEADER.items()}
        text = await asyncio.to_thread(pdf_text, pdf)
        for number, row in enumerate(text.splitlines()):
            label, _, value = row.partition(": ")
            if label in labels:
                fields[labels[label]] = value.strip()
            elif match := self.LINE.match(row):
                code, *numbers = match.groups()
                qty, price, amount = (Decimal(n.replace(",", "")) for n in numbers)
                lines.append(InvoiceLine(item_code=code, quantity=qty, unit_price=price, amount=amount))
            elif match := self.TOTAL.match(row):
                total = Decimal(match[1].replace(",", ""))
            elif number > 1 and not self.FURNITURE.match(row.strip()):  # The first two rows name the supplier.
                other.append(row.strip())
        return InvoiceFields(
            invoice_number=fields.get("invoice_number"), po_number=fields.get("po_number"),
            vendor_id=fields.get("vendor_id"), total=total, lines=lines, other_text="\n".join(other))


def split_clauses(document: str, text: str, doc_type: str, confidential: bool) -> list[Passage]:
    """One passage per numbered clause, plus one for whatever comes before clause 1."""
    parts = re.split(r"^(?=\d+\. [A-Z])", text, flags=re.MULTILINE)
    return [Passage(document=document, clause=part.splitlines()[0] if n else "Title and dates", text=part.strip(),
                    doc_type=doc_type, confidential=confidential)
            for n, part in enumerate(parts) if part.strip()]


def indexed_clauses(data: Path) -> list[tuple[str, str, Passage]]:
    """Every clause that contract search may return, with its vendor and the group allowed to read it."""
    found = []
    with (data / "ap-share" / "document_manifest.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["doc_type"] in INDEXED:
                text = pdf_text((data / row["share"] / row["path"]).read_bytes())
                found += [(row["vendor_id"], row["allowed_group"], p) for p in split_clauses(
                    row["path"], text, row["doc_type"], row["confidentiality"] == "confidential")]
    return found


class LocalContractSearch:
    """Keyword search over contracts, amendments and policy, trimmed by document group."""

    def __init__(self, data: Path):
        # Vendor, allowed group, passage, words.
        self._entries = [(vendor, group, p, Counter(self._words(p.text))) for vendor, group, p in indexed_clauses(data)]

    @staticmethod
    def _words(text: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def _allowed(self, vendor_id: str, groups: list[str]):
        # Policy has no vendor. Another vendor's contract is never a result, whoever asks.
        return [(p, words) for vendor, group, p, words in self._entries
                if group in groups and vendor in (vendor_id, "")]

    async def search(self, query: str, vendor_id: str, groups: list[str], top: int = 5) -> list[Passage]:
        entries, terms = self._allowed(vendor_id, groups), set(self._words(query))
        weight = {t: math.log(1 + len(entries) / (1 + sum(t in words for _, words in entries))) for t in terms}
        scored = [(sum(weight[t] * words[t] / (words[t] + 1) for t in terms), p) for p, words in entries]
        return [p for score, p in sorted(scored, key=lambda s: -s[0])[:top] if score > 0]

    async def amendments(self, vendor_id: str, groups: list[str]) -> list[Passage]:
        return [p for p, _ in self._allowed(vendor_id, groups) if p.doc_type == "amendment"]
