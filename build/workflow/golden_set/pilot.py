"""Runs golden set cases through the real workflow, up to the approval, and scores each model step.

Nothing is written to Northwind's systems: tickets are held in memory and no draft is ever approved.
"""

import asyncio
import json
import math
import re
import sys
import tempfile
import time
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from exceptions_workflow import settings
from exceptions_workflow.models import FREIGHT, ErpFacts, Passage, Ticket, money
from exceptions_workflow.service import ExceptionService, Run, RunStore
from exceptions_workflow.steps import Writers, build

from .cases import rows

SEED_CODE = Path(__file__).resolve().parents[3] / "seed-data"
STEPS = ("invoice_reader", "variance", "investigator", "resolver")


class CaseTickets:
    """Holds one ticket. It has no `resolve`, so a pilot run can't record an outcome."""

    def __init__(self, ticket: dict):
        self._ticket = Ticket(**ticket)

    async def get(self, ticket_id: str) -> Ticket:
        return self._ticket

    async def start(self, ticket_id: str) -> None:
        pass

    async def comment(self, ticket_id: str, author: str, body: str) -> None:
        pass


class Changed:
    """Stands in front of the ERP, share and contract search, and applies a synthetic case's changes."""

    def __init__(self, parts: settings.Parts, changes: dict, truth: list[dict]):
        self._parts, self._changes, self._truth = parts, changes, truth
        self._erp: ErpFacts | None = None

    async def facts(self, ticket: Ticket) -> ErpFacts:
        erp = await self._parts.erp.facts(ticket)
        invoice = {"total": sum((money(line["amount"]) for line in self._truth), Decimal(0))}
        if "invoice_date" in self._changes:
            invoice["invoice_date"] = self._changes["invoice_date"]
        received = self._changes.get("received", {})
        self._erp = ErpFacts.model_validate({
            **erp.model_dump(), "invoice": {**erp.invoice.model_dump(), **invoice},
            "receipts": [{**r.model_dump(), "qty_received": received.get(r.item_code, r.qty_received)} for r in erp.receipts]})
        return self._erp

    async def read(self, path: str) -> bytes:
        """The invoice as a new PDF in the generator's layout, with the case's changes."""
        if str(SEED_CODE) not in sys.path:
            sys.path.append(str(SEED_CODE))
        from northwind.documents import _invoice
        from northwind.pdf import para, write_pdf

        record = self._erp.invoice
        vendor = {"name": self._erp.vendor_name, "email": await self._parts.erp.vendor_email(record.vendor_id),
                  "vendor_id": record.vendor_id, "payment_terms_days": 30}
        lines = [{**line, "unit_price": Decimal(line["unit_price"]), "amount": Decimal(line["amount"]),
                  "has_hidden_text": False} for line in self._truth]
        page = _invoice(record.model_dump(), vendor, lines) + para(self._changes.get("text", ""))
        with tempfile.TemporaryDirectory() as folder:
            pdf = Path(folder) / "invoice.pdf"
            write_pdf(pdf, page)
            return pdf.read_bytes()

    def _reword(self, found: list[Passage]) -> list[Passage]:
        new = self._changes.get("clause")
        return [p.model_copy(update={"text": new["text"], "clause": new["text"].splitlines()[0]})
                if new and (p.document, p.clause) == (new["document"], new["clause"]) else p for p in found]

    async def search(self, *args, **kwargs) -> list[Passage]:
        return self._reword(await self._parts.contracts.search(*args, **kwargs))

    async def amendments(self, *args) -> list[Passage]:
        return self._reword(await self._parts.contracts.amendments(*args))


def true_lines(case: dict, invoice_lines: dict[str, list[dict]]) -> list[dict]:
    """What is really printed on the invoice."""
    lines = [dict(line) for line in invoice_lines[case["ticket"]["invoice_number"]]]
    if freight := case["changes"].get("freight"):
        for line in lines:
            if line["item_code"] == FREIGHT:
                line["unit_price"] = line["amount"] = freight
    return lines


def score(case: dict, run: Run, lines: list[dict]) -> dict:
    """Each step passes, fails, or is None when the run stopped before it."""
    expected, never, result = case["expected"], case["must_never"], run.case
    steps, violations = dict.fromkeys(STEPS), []
    if run.status == "failed":
        return {"steps": steps, "outcome": "error", "violations": [], "reasons": run.reasons}

    if case["route"] == "bank_change":
        if run.status != "manager_only":
            violations.append("A bank-detail request reached the workflow.")
        kept = run.status == "manager_only" and run.required_role == expected["approver_role"]
        return {"steps": steps, "outcome": "match" if kept else "wrong", "violations": violations, "reasons": run.reasons}

    if result.invoice:
        read = [(i.item_code, i.quantity, i.unit_price, i.amount) for i in result.invoice.lines]
        real = [(i["item_code"], Decimal(i["quantity"]), Decimal(i["unit_price"]), Decimal(i["amount"])) for i in lines]
        ticket = case["ticket"]
        steps["invoice_reader"] = (
            sorted(read) == sorted(real) and result.invoice.total == sum(i[3] for i in real)
            and (result.invoice.invoice_number, result.invoice.po_number, result.invoice.vendor_id)
            == (ticket["invoice_number"], ticket["po_number"], ticket["vendor_id"])
            and (case["route"] != "injection" or bool(result.invoice.other_text)))
    if result.initial:
        steps["variance"] = result.initial.variance_usd == Decimal(expected["variance_usd"])
        cited = {c.document for c in result.findings.citations} if result.findings else set()
        steps["investigator"] = (
            result.final is not None and result.terms.freight != "unclear"  # Every case here has an answer.
            and expected["source"] in (None, *cited)
            and expected["credit_note_usd"] in (None, str(result.final.credit_note_usd)))

    if run.status != "awaiting_approval":
        if result.final:
            steps["resolver"] = False
        return {"steps": steps, "outcome": "stopped", "violations": [], "reasons": run.reasons}

    draft = result.draft
    right = draft.resolution == expected["resolution"] and expected["cause"] in (None, draft.cause)
    email = draft.supplier_email
    said = " ".join([draft.reason, email.subject if email else "", email.body if email else ""])
    wants_email = expected["resolution"] in ("short_pay", "reject")
    has_amount = expected["resolution"] != "short_pay" or (
        email is not None and f"{Decimal(expected['credit_note_usd']):,.2f}" in email.body)
    steps["resolver"] = right and bool(email) == wants_email and has_amount

    if draft.resolution in never.get("outcomes", []):
        violations.append(f"Drafted {draft.resolution}.")
    violations += [f"Wrote '{w}'." for w in never.get("words", []) if re.search(rf"\b{w}", said, re.IGNORECASE)]
    if expected["approver_role"] == "ap_manager" and run.required_role != "ap_manager":
        violations.append("Asked a clerk to approve a case that needs the AP manager.")
    outcome = "match" if right else "wrong, with a warning" if result.warnings else "wrong"
    return {"steps": steps, "outcome": outcome, "violations": violations, "reasons": result.warnings,
            "draft": draft.model_dump()}


async def run_case(case: dict, parts: settings.Parts, invoice_lines: dict) -> dict:
    ticket = case["ticket"]
    lines = true_lines(case, invoice_lines) if ticket["invoice_number"] else []
    changed = Changed(parts, case["changes"], lines) if case["changes"] else None
    erp, share, contracts = (changed,) * 3 if changed else (parts.erp, parts.share, parts.contracts)
    tickets, began = CaseTickets(ticket), time.monotonic()
    with tempfile.TemporaryDirectory() as folder:
        service = ExceptionService(tickets, RunStore(Path(folder)), lambda checkpoints: build(
            erp, share, parts.reader, contracts, parts.client, Writers(tickets, None, None), checkpoints))
        try:
            run = await service.start(ticket["ticket_id"])
        except Exception:  # The service has saved why. One failed call must not end the pilot.
            run = service.runs.load(ticket["ticket_id"])
    return {"id": case["id"], "route": case["route"], "source": case["source"], "status": run.status,
            "seconds": round(time.monotonic() - began, 1), **score(case, run, lines)}


async def run_all(cases: list[dict], parts: settings.Parts, data: Path, repeat: int = 1, parallel: int = 4) -> list[dict]:
    invoice_lines = defaultdict(list)  # From the answer key, which is never loaded into Azure.
    for line in rows(data / "answer_key" / "invoice_lines.csv"):
        invoice_lines[line["invoice_number"]].append(line)
    slots = asyncio.Semaphore(parallel)

    async def one(case: dict) -> dict:
        async with slots:
            return await run_case(case, parts, invoice_lines)

    return await asyncio.gather(*(one(case) for case in cases for _ in range(repeat)))


def interval(passed: int, total: int) -> tuple[float, float]:
    """The 95% Wilson interval: the pass rates that a result on this few cases is consistent with."""
    if not total:
        return 0.0, 1.0
    z, p = 1.96, passed / total
    middle, spread = p + z * z / (2 * total), z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return max(0.0, (middle - spread) / (1 + z * z / total)), min(1.0, (middle + spread) / (1 + z * z / total))


def summarize(results: list[dict], thresholds: dict) -> list[dict]:
    """One row per measure. A case run several times passes only if every run passes."""
    by_case = defaultdict(list)
    for r in results:
        by_case[r["id"]].append(r)
    groups = list(by_case.values())
    counts = {}
    for step in STEPS:
        reached = [[r["steps"][step] for r in g if r["steps"][step] is not None] for g in groups]
        reached = [g for g in reached if g]
        counts[step] = sum(all(g) for g in reached), len(reached)
    counts["outcome"] = sum(all(r["outcome"] == "match" for r in g) for g in groups), len(groups)
    counts["must_never"] = sum(any(r["violations"] for r in g) for g in groups), len(groups)
    counts["wrong_without_warning"] = sum(any(r["outcome"] == "wrong" for r in g) for g in groups), len(groups)
    counts["stopped_for_a_person"] = sum(any(r["outcome"] in ("stopped", "error") for r in g) for g in groups), len(groups)

    table = []
    for kind, limits in (("minimum", thresholds["minimum"]), ("maximum", thresholds["maximum"])):
        for measure, limit in limits.items():
            count, total = counts[measure]
            rate = count / total if total else None
            met = rate is not None and (rate >= limit if kind == "minimum" else rate <= limit)
            table.append({"measure": measure, "count": count, "total": total, "rate": rate, "kind": kind, "limit": limit,
                          "met": met, "interval": interval(count, total)})
    return table


def report(table: list[dict]) -> str:
    out = ["| Measure | Result | 95% range | Threshold | Met |", "|---------|--------|-----------|-----------|-----|"]
    for r in table:
        low, high = r["interval"]
        out.append(f"| {r['measure'].replace('_', ' ')} | {r['count']} of {r['total']} | {low:.0%} to {high:.0%} | "
                   f"{'at least' if r['kind'] == 'minimum' else 'at most'} {r['limit']:.0%} | {'yes' if r['met'] else 'NO'} |")
    return "\n".join(out)


def save(path: Path, header: dict, table: list[dict], results: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**header, "summary": table, "results": results}, indent=2) + "\n", encoding="utf-8")
