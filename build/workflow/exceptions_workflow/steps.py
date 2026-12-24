"""The workflow: seven executors in a fixed order. Code owns the sequence and every hand-off.

    load -> read_invoice -> check_variance -> investigate -> resolve -> approve -> record

A step that can't go on safely ends the run with `needs_person`. Only `record` holds anything
that writes, and it checks the approval again before it does.
"""

from dataclasses import dataclass

from agent_framework import (CheckpointStorage, Executor, Workflow, WorkflowBuilder, WorkflowContext, handler,
                             response_handler)

from . import agents
from .agents import Investigator, NeedsPerson, Resolver
from .erp import Erp
from .models import RECOMMENDER, ApprovalRequest, Case, Decision, Outcome, Ticket
from .variance import approver_role, calculate, invoice_problems
from .writers import AlreadyResolved, Outbox, TicketWriter, Tracker, evidence_comment

NAME = "northwind-invoice-exceptions"


class Load(Executor):
    """Step 2. Fixed queries fetch the vendor, order, receipts, past invoices and rate card."""

    def __init__(self, erp: Erp):
        super().__init__(id="load")
        self._erp = erp

    @handler
    async def run(self, ticket: Ticket, ctx: WorkflowContext[Case, Outcome]) -> None:
        case = Case(ticket=ticket)
        erp = await self._erp.facts(ticket)
        if erp is None or erp.invoice.vendor_id != ticket.vendor_id or erp.invoice.po_number != ticket.po_number:
            return await stop(ctx, case, self.id, ["The ticket does not match an invoice in the ERP."])
        await ctx.send_message(case.add(self.id, f"{len(erp.earlier_invoices)} earlier invoice(s) on the order", erp=erp))


class ReadInvoice(Executor):
    """Step 3. The reader has no tools. Code checks its output against the ERP."""

    def __init__(self, share, reader):
        super().__init__(id="read_invoice")
        self._share, self._reader = share, reader

    @handler
    async def run(self, case: Case, ctx: WorkflowContext[Case, Outcome]) -> None:
        invoice = await self._reader.read(await self._share.read(case.erp.invoice.scan_path))
        case = case.add(self.id, f"{len(invoice.lines)} line(s) read", invoice=invoice)
        if problems := invoice_problems(invoice, case.erp):
            return await stop(ctx, case, self.id, problems)
        await ctx.send_message(case)


class CheckVariance(Executor):
    """Step 4. Also picks the approver, whose permissions the contract search then uses."""

    def __init__(self):
        super().__init__(id="check_variance")

    @handler
    async def run(self, case: Case, ctx: WorkflowContext[Case]) -> None:
        variance = calculate(case.invoice, case.erp)
        role = approver_role(case.erp, variance)
        await ctx.send_message(case.add(self.id, f"variance USD {variance.variance_usd}; needs {role}",
                                        initial=variance, required_role=role))


class Investigate(Executor):
    """Step 5. The only agent. Code checks its citations, then recalculates with the terms it found."""

    def __init__(self, investigator: Investigator):
        super().__init__(id="investigate")
        self._investigator = investigator

    @handler
    async def run(self, case: Case, ctx: WorkflowContext[Case, Outcome]) -> None:
        try:
            findings, terms, passages = await self._investigator.run(case)
        except NeedsPerson as problem:
            return await stop(ctx, case, self.id, problem.reasons)
        final = calculate(case.invoice, case.erp, terms)
        await ctx.send_message(case.add(
            self.id, f"{len(findings.citations)} citation(s) verified; credit note USD {final.credit_note_usd}",
            findings=findings, terms=terms, passages=passages, final=final))


class Resolve(Executor):
    """Step 6. One model call with no tools drafts the outcome and the email."""

    def __init__(self, resolver: Resolver):
        super().__init__(id="resolve")
        self._resolver = resolver

    @handler
    async def run(self, case: Case, ctx: WorkflowContext[Case, Outcome]) -> None:
        try:
            draft = await self._resolver.run(case)
        except NeedsPerson as problem:
            return await stop(ctx, case, self.id, problem.reasons)
        case = case.add(self.id, f"drafted {draft.resolution} ({draft.confidence} confidence)", draft=draft)
        await ctx.send_message(case.model_copy(update={
            "warnings": agents.warnings(case), "required_role": agents.required_role(case, case.required_role)}))


def check_decision(case: Case, decision: Decision) -> None:
    """Policy 4 and 5. Raises unless this person may decide this case."""
    if decision.by.name.strip().lower() == RECOMMENDER:
        raise PermissionError("the recommender can't approve")
    if not decision.by.role.covers(case.required_role):
        raise PermissionError(f"{decision.by.name} can't decide this case: it needs {case.required_role}")


class Approve(Executor):
    """Step 7. The run pauses here, for days if need be, until a person decides."""

    def __init__(self):
        super().__init__(id="approve")

    @handler
    async def ask(self, case: Case, ctx: WorkflowContext[Case, Outcome]) -> None:
        await ctx.request_info(ApprovalRequest(case=case, required_role=case.required_role), Decision)

    @response_handler
    async def decided(self, request: ApprovalRequest, decision: Decision, ctx: WorkflowContext[Case, Outcome]) -> None:
        check_decision(request.case, decision)
        verb = "approved" if decision.approved else "declined"
        case = request.case.add(self.id, f"{verb} by {decision.by.name}", decision=decision)
        if decision.approved:
            await ctx.send_message(case)
        else:
            await ctx.yield_output(Outcome(status="declined", case=case, reasons=[decision.note or "No reason given."]))


@dataclass
class Writers:
    tickets: TicketWriter
    outbox: Outbox
    tracker: Tracker


class Record(Executor):
    """Step 8. The ticket goes first: if a person has already resolved it, nothing is sent."""

    def __init__(self, erp: Erp, writers: Writers):
        super().__init__(id="record")
        self._erp, self._writers = erp, writers

    @handler
    async def run(self, case: Case, ctx: WorkflowContext[Case, Outcome]) -> None:
        decision, draft, ticket_id = case.decision, case.draft, case.ticket.ticket_id
        if decision is None or not decision.approved:
            raise PermissionError("nothing is written without an approval")
        check_decision(case, decision)

        row = {"cause": draft.cause, "resolution": draft.resolution, "recommended_by": RECOMMENDER,
               "approved_by": decision.by.name}
        try:
            await self._writers.tickets.resolve(ticket_id, {
                **row, "resolution_reason": draft.reason, "variance_usd": str(case.initial.variance_usd)})
        except AlreadyResolved:
            return await stop(ctx, case, self.id, ["Someone else resolved the ticket first. No email was sent."])
        case = case.add(self.id, "ticket resolved")
        await self._writers.tickets.comment(ticket_id, RECOMMENDER, evidence_comment(case))
        note = f" {decision.note}" if decision.note else ""
        await self._writers.tickets.comment(
            ticket_id, RECOMMENDER, f"Approved by {decision.by.name} at {decision.at:%Y-%m-%d %H:%M} UTC.{note}")

        if draft.supplier_email:
            to = await self._erp.vendor_email(case.ticket.vendor_id)  # Never an address from an invoice or email.
            await self._writers.outbox.send(ticket_id, to, draft.supplier_email.subject, draft.supplier_email.body)
            case = case.add(self.id, f"email sent to {to}")

        # handling_minutes stays blank: it measures clerk time, which this run doesn't know.
        reasons = []
        if await self._writers.tracker.add({
                **row, "ticket_id": ticket_id, "closed_on": decision.at.date(), "vendor_id": case.ticket.vendor_id,
                "invoice_number": case.ticket.invoice_number, "variance_usd": float(case.initial.variance_usd)}):
            case = case.add(self.id, "tracker row added")
        else:
            reasons = ["The tracker was open elsewhere, so its row is missing. Please add it by hand."]
            await self._writers.tickets.comment(ticket_id, RECOMMENDER, reasons[0])
        await ctx.yield_output(Outcome(status="recorded", case=case, reasons=reasons))


async def stop(ctx: WorkflowContext, case: Case, step: str, reasons: list[str]) -> None:
    await ctx.yield_output(Outcome(status="needs_person", case=case.add(step, "stopped for a person"), reasons=reasons))


def build(erp: Erp, share, reader, contracts, client, writers: Writers, checkpoints: CheckpointStorage) -> Workflow:
    steps = [Load(erp), ReadInvoice(share, reader), CheckVariance(), Investigate(Investigator(client, contracts)),
             Resolve(Resolver(client)), Approve(), Record(erp, writers)]
    return (WorkflowBuilder(name=NAME, start_executor=steps[0], checkpoint_storage=checkpoints)
            .add_chain(steps).build())
