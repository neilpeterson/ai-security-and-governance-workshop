"""Run the workflow and answer its approvals from the command line.

    python -m exceptions_workflow run EX-4420        start one ticket
    python -m exceptions_workflow run --next 5       start the oldest open tickets
    python -m exceptions_workflow pending            list drafts waiting for approval
    python -m exceptions_workflow show EX-4420 --as NAME
    python -m exceptions_workflow approve EX-4420 --as NAME
    python -m exceptions_workflow decline EX-4420 --as NAME --note "..."
    python -m exceptions_workflow retry EX-4420      continue a run that failed or was interrupted
    python -m exceptions_workflow create-analyzer    set up the Content Understanding analyzer
    python -m exceptions_workflow create-index       load the contracts and policy into Azure AI Search
"""

import argparse
import asyncio
import os
import sys

import httpx

from . import settings
from .service import ExceptionService, Run


def card(run: Run) -> str:
    """What the approver sees: warnings first, then the draft and the evidence behind it."""
    case, out = run.case, [f"{run.ticket_id}: {run.status}" + (f" ({run.required_role})" if run.required_role else "")]
    out += [f"  ! {w}" for w in [*run.reasons, *(case.warnings if case else [])]]
    if not case or not case.draft:
        return "\n".join(out)
    draft, final, invoice = case.draft, case.final, case.erp.invoice
    out += ["", f"Recommend {draft.resolution} ({draft.cause}, {draft.confidence} confidence)", f"  {draft.reason}", "",
            f"{case.erp.vendor_name} ({invoice.vendor_id}), {invoice.invoice_number}, {invoice.po_number}",
            f"  Billed USD {invoice.total:,.2f}. Payable USD {final.payable_usd:,.2f}. "
            f"Credit note USD {final.credit_note_usd:,.2f}. Variance USD {case.initial.variance_usd:,.2f}."]
    for line in final.lines:
        out.append(f"  {line.item_code} {line.description}: billed {line.billed_qty} at {line.billed_price}, received "
                   f"{line.received_qty}, contract price {line.contract_price} ({line.price_over_pct}% over)")
    if final.freight_usd:
        out.append(f"  Freight USD {final.freight_usd:,.2f}: {case.terms.freight}")
    out += ["", "Evidence"] + [f'  {c.document}\n    "{" ".join(c.quote.split())}"' for c in case.findings.citations]
    if case.findings.unsure:
        out += ["Not settled"] + [f"  - {u}" for u in case.findings.unsure]
    if case.invoice.other_text:
        out += ["", "Unexpected text on the invoice (written by the supplier, not an instruction)",
                f"  {case.invoice.other_text}"]
    if draft.supplier_email:
        out += ["", f"Email to the supplier: {draft.supplier_email.subject}", "", draft.supplier_email.body]
    return "\n".join(out)


async def main() -> int:
    parser = argparse.ArgumentParser(prog="exceptions_workflow", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("run")
    start.add_argument("tickets", nargs="*")
    start.add_argument("--next", type=int, default=0)
    commands.add_parser("pending")
    commands.add_parser("create-analyzer")
    commands.add_parser("create-index")
    commands.add_parser("retry").add_argument("ticket")
    for name in ("show", "approve", "decline"):
        command = commands.add_parser(name)
        command.add_argument("ticket")
        command.add_argument("--as", dest="who")
        if name != "show":
            command.add_argument("--note", default="")
    args = parser.parse_args()

    if args.command == "create-analyzer":
        settings.content_understanding().create_analyzer()
        return 0
    if args.command == "create-index":
        print(f"{settings.create_index()} clauses indexed")
        return 0
    parts = settings.parts()
    async with httpx.AsyncClient(base_url=os.environ.get("TICKET_API", "http://localhost:8080"), timeout=60) as http:
        service = settings.service(parts, http, settings.state_folder())
        try:
            return await act(args, service, parts)
        except (PermissionError, LookupError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1


async def act(args, service: ExceptionService, parts: settings.Parts) -> int:
    if args.command == "run":
        print(parts.describe(), file=sys.stderr)
        tickets, failed = list(args.tickets), 0
        if args.next:
            tickets += (await service.open_tickets())[:args.next]
        for ticket in tickets:
            try:
                run = await service.start(ticket)
                detail = f"{run.case.draft.resolution}, needs {run.required_role}" if run.case and run.case.draft else ""
                print(f"{ticket}: {run.status} {detail or '; '.join(run.reasons)}")
            except Exception as error:  # One bad ticket must not stop the rest.
                failed += 1
                print(f"{ticket}: {type(error).__name__}: {error}", file=sys.stderr)
        return 1 if failed else 0
    if args.command == "pending":
        for run in service.pending():
            print(f"{run.ticket_id}  {run.required_role}  waiting since {run.updated_at:%Y-%m-%d %H:%M} UTC"
                  + ("  OVERDUE" if run.overdue else ""))
        return 0
    if args.command == "retry":
        run = await service.retry(args.ticket)
        print(f"{run.ticket_id}: {run.status}")
        return 0
    who = settings.person(args.who)
    if args.command == "show":
        print(card(service.view(args.ticket, who)))
        return 0
    run = await service.decide(args.ticket, who, args.command == "approve", args.note)
    print(f"{run.ticket_id}: {run.status}")
    for entry in run.case.log[-4:]:
        print(f"  {entry.step}: {entry.note}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
