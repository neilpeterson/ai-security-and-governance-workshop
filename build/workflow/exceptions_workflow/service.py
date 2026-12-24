"""What sits around the workflow: the trigger, the approval service and the run store.

One folder per ticket holds the run's status, its full record and its checkpoints. Drafts wait here
because the ticket API accepts an outcome only when a ticket is resolved.
"""

import os
import re
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Literal

from agent_framework import CheckpointStorage, FileCheckpointStorage, Workflow
from pydantic import BaseModel

from . import models
from .models import RECOMMENDER, Case, Decision, Outcome, Person, Role, Ticket, now
from .steps import NAME, check_decision
from .writers import TicketWriter

REMIND_AFTER = timedelta(hours=24)
# Restoring a checkpoint may create these types and nothing else of ours.
CHECKPOINT_TYPES = [f"{m.__module__}:{m.__qualname__}" for m in vars(models).values()
                    if isinstance(m, type) and m.__module__ == models.__name__]


class Run(BaseModel):
    ticket_id: str
    status: Literal["running", "awaiting_approval", "recorded", "declined", "needs_person", "manager_only", "failed"]
    updated_at: datetime
    request_id: str | None = None
    checkpoint_id: str | None = None
    required_role: Role | None = None
    reasons: list[str] = []
    case: Case | None = None

    @property
    def overdue(self) -> bool:
        return self.status == "awaiting_approval" and now() - self.updated_at > REMIND_AFTER


class RunStore:
    def __init__(self, folder: Path):
        self._folder = folder

    def _path(self, ticket_id: str) -> Path:
        if not re.fullmatch(r"EX-\d{1,10}", ticket_id):
            raise ValueError(f"not a ticket number: {ticket_id}")
        return self._folder / ticket_id

    def claim(self, ticket_id: str) -> bool:
        """True for the first caller only, so each ticket starts once."""
        self._folder.mkdir(parents=True, exist_ok=True)
        try:
            self._path(ticket_id).mkdir(mode=0o700)
        except FileExistsError:
            return False
        return True

    def checkpoints(self, ticket_id: str) -> FileCheckpointStorage:
        return FileCheckpointStorage(self._path(ticket_id) / "checkpoints", allowed_checkpoint_types=CHECKPOINT_TYPES)

    def save(self, run: Run) -> Run:
        path = self._path(run.ticket_id) / "run.json"
        new = path.with_suffix(".new")
        new.write_text(run.model_dump_json(indent=2), encoding="utf-8")
        os.replace(new, path)
        return run

    def load(self, ticket_id: str) -> Run:
        path = self._path(ticket_id) / "run.json"
        if not path.exists():
            raise LookupError(f"{ticket_id} has no run")
        return Run.model_validate_json(path.read_text(encoding="utf-8"))

    def all(self) -> list[Run]:
        return [self.load(p.parent.name) for p in sorted(self._folder.glob("EX-*/run.json"))]


class ExceptionService:
    def __init__(self, tickets: TicketWriter, runs: RunStore, build: Callable[[CheckpointStorage], Workflow]):
        self._tickets, self.runs, self._build = tickets, runs, build

    async def start(self, ticket_id: str) -> Run:
        """Step 1. The trigger: route the ticket, then start its run. No model has run at this point."""
        ticket = await self._tickets.get(ticket_id)
        if ticket.status == "resolved":
            raise ValueError(f"{ticket_id} is already resolved")
        if not self.runs.claim(ticket_id):
            return self.runs.load(ticket_id)
        return await self._route(ticket, self.runs.save(Run(ticket_id=ticket_id, status="running", updated_at=now())))

    async def _route(self, ticket: Ticket, run: Run) -> Run:
        ticket_id = ticket.ticket_id
        try:
            # Bank-detail requests arrive by supplier email, and so does anything else a person must sort.
            # Neither enters the workflow.
            if ticket.source != "match_job" or not ticket.invoice_number or not ticket.po_number:
                reason = ("Supplier request, not automated. If it asks to change bank details, the AP manager calls the "
                          "supplier on the number already on file. Do not use any number given in the request.")
                await self._tickets.comment(ticket_id, RECOMMENDER, reason)
                return self._update(run, status="manager_only", required_role=Role.manager, reasons=[reason])
            await self._tickets.start(ticket_id)
        except Exception as error:
            self._update(run, status="failed", reasons=[f"{type(error).__name__} in the trigger"])
            raise
        return await self._advance(run, message=ticket)

    async def open_tickets(self) -> list[str]:
        """The oldest open tickets that have no run yet."""
        started = {r.ticket_id for r in self.runs.all()}
        return [t for t in await self._tickets.open_tickets() if t not in started]

    def pending(self) -> list[Run]:
        return [r for r in self.runs.all() if r.status == "awaiting_approval"]

    def view(self, ticket_id: str, person: Person) -> Run:
        """A run's evidence, for people whose role covers it. V-013's clauses stay with the managers."""
        run = self.runs.load(ticket_id)
        if run.required_role and not person.role.covers(run.required_role):
            raise PermissionError(f"{ticket_id} is for {run.required_role} only")
        return run

    async def decide(self, ticket_id: str, person: Person, approved: bool, note: str = "") -> Run:
        """Record a signed-in person's decision and let the run continue."""
        run = self.runs.load(ticket_id)
        if run.status != "awaiting_approval":
            raise ValueError(f"{ticket_id} is not waiting for approval (it is {run.status})")
        decision = Decision(approved=approved, by=person, note=note)
        check_decision(run.case, decision)
        checkpoint, request = run.checkpoint_id, run.request_id
        run = self._update(run, status="running")
        return await self._advance(run, checkpoint_id=checkpoint, responses={request: decision})

    async def retry(self, ticket_id: str) -> Run:
        """Pick up a failed or interrupted run from its last checkpoint. An approval already given still counts."""
        run = self.runs.load(ticket_id)
        if run.status not in ("failed", "running"):
            raise ValueError(f"{ticket_id} has nothing to retry (it is {run.status})")
        latest = await self.runs.checkpoints(ticket_id).get_latest(workflow_name=NAME)
        run = self._update(run, status="running", reasons=[])
        if latest:
            return await self._advance(run, checkpoint_id=latest.checkpoint_id)
        return await self._route(await self._tickets.get(ticket_id), run)

    async def _advance(self, run: Run, **how) -> Run:
        """Run the workflow until it finishes or pauses, and save where it got to."""
        storage = self.runs.checkpoints(run.ticket_id)
        try:
            result = await self._build(storage).run(**how)
        except Exception as error:
            self._update(run, status="failed", reasons=[f"{type(error).__name__}: {error}"[:500]])
            raise
        if requests := result.get_request_info_events():
            latest = await storage.get_latest(workflow_name=NAME)
            case = requests[0].data.case
            return self._update(run, status="awaiting_approval", request_id=requests[0].request_id,
                                checkpoint_id=latest.checkpoint_id, required_role=case.required_role, case=case)
        outcome: Outcome = result.get_outputs()[0]
        run = self._update(run, status=outcome.status, reasons=outcome.reasons, case=outcome.case, request_id=None,
                           required_role=outcome.case.required_role or _role_before_variance(outcome.case))
        if outcome.status != "recorded":
            who = f" by {outcome.case.decision.by.name}" if outcome.status == "declined" else ""
            verdict = f"Draft declined{who}." if who else "The workflow stopped."
            await self._tickets.comment(run.ticket_id, RECOMMENDER, "\n- ".join(
                [f"{verdict} A person needs to finish this ticket.", *outcome.reasons]))
        return run

    def _update(self, run: Run, **changes) -> Run:
        return self.runs.save(run.model_copy(update={**changes, "updated_at": now()}))


def _role_before_variance(case: Case) -> Role:
    """Who takes over a run that stopped before the variance was known."""
    return Role.manager if case.erp is None or case.erp.is_confidential else Role.clerk
