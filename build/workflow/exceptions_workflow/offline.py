"""A stand-in for the model, so the workflow runs without Azure.

It follows simple rules that fit the seed data's contract wording. It shows that the workflow and
its controls work. It says nothing about how well a real model reads contracts or drafts emails.
"""

import json
import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from agent_framework import BaseChatClient, ChatResponse, Content, FunctionInvocationLayer, Message

from .models import AmendedPrice, Citation, Draft, Email, Findings, FreightTerm


class OfflineClient(FunctionInvocationLayer, BaseChatClient):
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
