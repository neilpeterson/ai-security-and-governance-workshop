"""Everything that writes. Only the recorder step and the trigger service hold these.

Each write can be repeated safely, so a run that stops half way can be retried.
"""

import asyncio
import io
import os
from email.message import EmailMessage
from pathlib import Path

import httpx

from .documents import FileBusy
from .models import Case, Ticket

TRACKER = "exceptions_tracker.xlsx"
MAX_COMMENT = 4000
MAX_REASON = 1000


class AlreadyResolved(Exception):
    """Someone else resolved the ticket first."""


class TicketReader:
    def __init__(self, http: httpx.AsyncClient):
        self._http = http

    async def _get(self, path: str, **params) -> dict:
        response = await self._http.get(path, params=params)
        response.raise_for_status()
        return response.json()

    async def get(self, ticket_id: str) -> Ticket:
        return Ticket(**await self._get(f"/tickets/{ticket_id}"))

    async def open_tickets(self) -> list[str]:
        """Every open ticket, oldest first."""
        found, total = [], 1
        while len(found) < total:
            page = await self._get("/tickets", status="open", limit=200, offset=len(found))
            if not page["items"]:
                break
            total = page["total"]
            found += [t["ticket_id"] for t in page["items"]]
        return found[::-1]


class TicketWriter(TicketReader):
    async def start(self, ticket_id: str) -> None:
        response = await self._http.put(f"/tickets/{ticket_id}/status", json={"status": "in_progress"})
        if response.status_code == 409:
            raise AlreadyResolved(ticket_id)
        response.raise_for_status()

    async def comment(self, ticket_id: str, author: str, body: str) -> None:
        """Add a comment, unless the ticket already has the same one."""
        body = body[:MAX_COMMENT]
        ticket = await self._get(f"/tickets/{ticket_id}")
        if any(c["author"] == author and c["body"] == body for c in ticket["comments"]):
            return
        response = await self._http.post(f"/tickets/{ticket_id}/comments", json={"author": author, "body": body})
        response.raise_for_status()

    async def resolve(self, ticket_id: str, outcome: dict) -> None:
        change = {**outcome, "status": "resolved", "resolution_reason": outcome["resolution_reason"][:MAX_REASON]}
        response = await self._http.put(f"/tickets/{ticket_id}/status", json=change)
        if response.status_code == 409:
            ticket = await self._get(f"/tickets/{ticket_id}")
            if all(ticket[k] == change[k] for k in ("resolution", "recommended_by", "approved_by")):
                return  # This run already did it, before it was interrupted.
            raise AlreadyResolved(ticket_id)
        response.raise_for_status()


class Outbox:
    """Northwind's mock systems have no mail server, so each email is saved as an .eml file."""

    def __init__(self, folder: Path):
        self._folder = folder

    async def send(self, key: str, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = "AP <ap@northwindtraders.example>"
        message["To"] = to
        message["Subject"] = " ".join(subject.split())  # A line break could add a header.
        message.set_content(body)
        self._folder.mkdir(parents=True, exist_ok=True)
        path = self._folder / f"{key}.eml"
        if not path.exists():
            new = path.with_suffix(".new")
            new.write_bytes(message.as_bytes())
            os.replace(new, path)


class Tracker:
    """The AP manager's spreadsheet, which feeds the weekly CFO report."""

    def __init__(self, share, attempts: int = 4, wait: float = 5):
        self._share, self._attempts, self._wait = share, attempts, wait

    async def add(self, row: dict) -> bool:
        """Add the row once. Returns False if the file stayed open elsewhere through every attempt."""
        for attempt in range(self._attempts):
            try:
                await self._share.update(TRACKER, lambda data: self._with_row(data, row))
                return True
            except FileBusy:
                if attempt < self._attempts - 1:
                    await asyncio.sleep(self._wait * 2**attempt)
        return False

    @staticmethod
    def _with_row(data: bytes, row: dict) -> bytes:
        import openpyxl

        book = openpyxl.load_workbook(io.BytesIO(data))
        sheet = book.active
        headers = [cell.value for cell in sheet[1]]
        key = headers.index("ticket_id")
        if any(r[key] == row["ticket_id"] for r in sheet.iter_rows(min_row=2, values_only=True)):
            return data
        # Text that starts with = would run as a formula, so every text cell is stored as text.
        sheet.append([row.get(h) for h in headers])
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"
        out = io.BytesIO()
        book.save(out)
        return out.getvalue()


def evidence_comment(case: Case) -> str:
    """The recommendation as it goes on the ticket. Confidential clauses are named, never quoted."""
    draft, final = case.draft, case.final
    secret = {p.document for p in case.passages if p.confidential}
    lines = [
        f"Recommend {draft.resolution}. {draft.reason}",
        f"Variance USD {case.initial.variance_usd:,.2f}. Payable USD {final.payable_usd:,.2f}. "
        f"Credit note USD {final.credit_note_usd:,.2f}. Confidence: {draft.confidence}.",
        "Evidence:",
    ]
    for c in case.findings.citations:
        quote = "(confidential, not quoted)" if c.document in secret else f'"{" ".join(c.quote.split())}"'
        lines.append(f"- {c.document}: {quote}")
    return "\n".join(lines)
