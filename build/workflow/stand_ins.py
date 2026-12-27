"""Stand-ins for the Azure services, so tests and evaluations are fast, free and repeatable.

The workflow never imports this file: it runs only against Azure. Each class has the same methods as
the service it replaces, and reads the folder that seed-data/generate.py writes.
"""

import asyncio
import json
import math
import os
import re
import sqlite3
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from agent_framework import BaseChatClient, ChatResponse, Content, FunctionInvocationLayer, Message

from exceptions_workflow.agents import STEP_LIMITS
from exceptions_workflow.documents import FileBusy, indexed_clauses, pdf_text
from exceptions_workflow.erp import Erp
from exceptions_workflow.models import (
    AmendedPrice, Citation, Draft, Email, Findings, FreightTerm, InvoiceFields, InvoiceLine, Passage)
from exceptions_workflow.settings import Parts


def parts(data: Path, **chosen) -> Parts:
    """Every part as a stand-in over a generated folder, except those given, such as a real model `client`."""
    return Parts(**{"erp": LocalErp(data / "erp.db"), "share": LocalShare(data / "ap-share"), "reader": TextInvoiceReader(),
                    "contracts": LocalContractSearch(data), "client": OfflineClient()} | chosen)


class LocalErp(Erp):
    """The SQLite file that seed-data/generate.py writes, with the same views as Azure SQL. Opened read-only."""

    def __init__(self, path: Path):
        if not path.exists():
            raise FileNotFoundError(f"{path} does not exist; run seed-data/generate.py first")
        self._uri = f"{path.resolve().as_uri()}?mode=ro"

    def _connect(self):
        conn = sqlite3.connect(":memory:", uri=True)
        conn.execute("ATTACH DATABASE ? AS agent", [self._uri])
        return conn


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


class LocalContractSearch:
    """Keyword search over contracts, amendments and policy, trimmed by document group."""

    def __init__(self, data: Path):
        # Vendor, allowed group, passage, words.
        self._entries = [(vendor, group, p, Counter(self._words(p.text))) for vendor, group, p in indexed_clauses(
            lambda share, path: (data / share / path).read_bytes())]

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


class OfflineClient(FunctionInvocationLayer, BaseChatClient):
    """Follows simple rules that fit the seed data's contract wording, in place of a model.

    It shows that the workflow and its controls work. It says nothing about how well a real model
    reads contracts or drafts emails.
    """

    def __init__(self):
        super().__init__(function_invocation_configuration=STEP_LIMITS)

    async def _answer(self, messages: Sequence[Message], options: Mapping[str, Any]) -> ChatResponse:
        ask = json.loads(next(m.text for m in messages if m.role == "user"))
        if options.get("response_format") is Draft:
            return self._say(draft(ask))
        results = [c.result for m in messages for c in m.contents if c.type == "function_result"]
        if not results:
            call = Content.from_function_call("call-1", "search_contracts", arguments={"query": query(ask["facts"])})
            return ChatResponse(messages=[Message(role="assistant", contents=[call])])
        return self._say(findings(ask, [p for r in results for p in json.loads(r)]))

    @staticmethod
    def _say(answer) -> ChatResponse:
        return ChatResponse(messages=[Message(role="assistant", contents=[answer.model_dump_json()])])

    def _inner_get_response(self, *, messages, stream, options, **kwargs):
        if stream:
            raise NotImplementedError("the offline model does not stream")
        return self._answer(messages, options)


def query(facts: dict) -> str:
    if facts["duplicate_of"]:
        return "duplicate invoices already invoiced"
    if float(facts["freight_usd"]):
        return "freight shipping handling separate invoice line"
    if any(not line["qty_within_tolerance"] for line in facts["lines"]):
        return "quantity tolerance billed quantity received"
    return "price tolerance invoiced unit price credit note"


def findings(ask: dict, found: list[dict]) -> Findings:
    citations, prices, freight = [], [], FreightTerm(status="not_billed", limit_usd=None, citation=None)
    billed = {line["item_code"] for line in ask["facts"]["lines"]}
    for p in ask["amendments"]:
        text = " ".join(p["text"].split())
        if match := re.search(r"the unit price of item (\S+) .*? to USD ([\d,]+\.\d\d)", text):
            starts = next(m[1] for o in ask["amendments"] if o["document"] == p["document"]
                          if (m := re.search(r"Effective (\d+ \w+ \d{4})", o["text"])))
            if match[1] in billed:
                citations.append(Citation(document=p["document"], quote=match[0]))
                prices.append(AmendedPrice(item_code=match[1], new_unit_price=match[2].replace(",", ""), citation=len(citations) - 1,
                                           effective_from=datetime.strptime(starts, "%d %B %Y").date().isoformat()))
    if float(ask["facts"]["freight_usd"]):
        clause = next((p for p in found if p["clause"].endswith("Freight") and p["document"].startswith("contracts/")), None)
        freight.status = "unclear"
        if clause:
            limit = re.search(r"up to USD (\d+)", clause["text"])
            citations.append(Citation(document=clause["document"], quote=" ".join(clause["text"].split())))
            freight = FreightTerm(status="payable" if limit else "not_payable", limit_usd=limit and limit[1],
                                  citation=len(citations) - 1)
    if not citations and found:
        citations.append(Citation(document=found[0]["document"], quote=" ".join(found[0]["text"].split())))
    return Findings(summary="Found by the offline rules.", citations=citations, amended_prices=prices, freight=freight, unsure=[])


def draft(ask: dict) -> Draft:
    facts, freight = ask["facts"], ask["freight_under_contract"]
    invoice, credit = facts["invoice_number"], float(facts["credit_note_usd"])
    over_qty = any(not line["qty_within_tolerance"] for line in facts["lines"])
    if facts["duplicate_of"]:
        resolution, cause, reason = "reject", "duplicate", f"Same PO, receipt and amount as {facts['duplicate_of']}."
    elif freight in ("over_limit", "unclear"):
        resolution, cause, reason = "escalate", "other", "The contract does not allow this freight charge without approval."
    elif credit:
        cause = "quantity" if over_qty else "other" if float(facts["freight_usd"]) else "price"
        resolution = "short_pay"
        reason = {"quantity": "Billed quantity exceeds goods received; pay for the quantity received.",
                  "other": "The contract includes freight in the unit price; freight line not payable.",
                  "price": "Unit price above contract price and tolerance; pay at contract price."}[cause]
    else:
        resolution = "approve"
        cause = ("contract_change" if ask["prices_changed_by_amendment"] else
                 "other" if float(facts["freight_usd"]) else "price")
        reason = {"contract_change": "A signed amendment raised the unit price; the rate card is out of date.",
                  "other": "The contract allows this freight charge.",
                  "price": "Variance is within the contract tolerance."}[cause]
    email = None
    if resolution == "reject":
        email = Email(subject=f"Invoice {invoice}: already invoiced", body=(
            f"Hello,\n\nInvoice {invoice} on {facts['po_number']} bills a delivery you have already invoiced as "
            f"{facts['duplicate_of']}. We will not pay it. Please cancel it.\n\nRegards,\nNorthwind Traders AP\n"))
    elif resolution == "short_pay":
        email = Email(subject=f"Invoice {invoice}: credit note needed", body=(
            f"Hello,\n\nOn invoice {invoice} for {facts['po_number']} we will pay USD {float(facts['payable_usd']):,.2f}. "
            f"{reason}\n\nPlease send a credit note for USD {credit:,.2f}.\n\nRegards,\nNorthwind Traders AP\n"))
    return Draft(resolution=resolution, cause=cause, reason=reason, confidence="medium", supplier_email=email)
