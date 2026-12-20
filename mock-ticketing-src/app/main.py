from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, Path, Query, Request
from fastapi.responses import JSONResponse

from .models import Comment, NewComment, Status, StatusChange, Ticket, TicketDetail, TicketPage
from .store import AlreadyResolved, NotFound, Store, from_environment

app = FastAPI(
    title="Northwind Ticketing API",
    version="1.0.0",
    description="Mock ticketing system holding Northwind's invoice exceptions.",
)


@lru_cache
def get_store() -> Store:
    return from_environment()


Tickets = Annotated[Store, Depends(get_store)]
TicketId = Annotated[str, Path(pattern=r"^EX-\d{1,10}$", examples=["EX-4411"])]
MISSING = {404: {"description": "No such ticket"}}


@app.exception_handler(NotFound)
def not_found(_: Request, exc: NotFound):
    return JSONResponse({"detail": f"ticket {exc} not found"}, 404)


@app.exception_handler(AlreadyResolved)
def already_resolved(_: Request, exc: AlreadyResolved):
    return JSONResponse({"detail": f"ticket {exc} is already resolved"}, 409)


@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"status": "ok"}


@app.get("/tickets", operation_id="listTickets", tags=["tickets"])
def list_tickets(
    store: Tickets,
    status: Status | None = None,
    queue: str | None = None,
    vendor_id: str | None = None,
    po_number: str | None = None,
    invoice_number: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TicketPage:
    """List tickets, newest first."""
    filters = {"status": status, "queue": queue, "vendor_id": vendor_id,
               "po_number": po_number, "invoice_number": invoice_number}
    return store.list_tickets(filters, limit, offset)


@app.get("/tickets/{ticket_id}", operation_id="getTicket", tags=["tickets"], responses=MISSING)
def get_ticket(store: Tickets, ticket_id: TicketId) -> TicketDetail:
    """Get one ticket with its comments."""
    return store.get_ticket(ticket_id)


@app.post("/tickets/{ticket_id}/comments", operation_id="addTicketComment", tags=["tickets"],
          status_code=201, responses=MISSING)
def add_comment(store: Tickets, ticket_id: TicketId, comment: NewComment) -> Comment:
    """Add a comment to a ticket."""
    return store.add_comment(ticket_id, comment.author, comment.body)


@app.put("/tickets/{ticket_id}/status", operation_id="setTicketStatus", tags=["tickets"],
         responses=MISSING | {409: {"description": "Ticket is already resolved"}})
def set_status(store: Tickets, ticket_id: TicketId, change: StatusChange) -> Ticket:
    """Change a ticket's status. A resolved ticket cannot be changed."""
    return store.set_status(ticket_id, change.model_dump(mode="json", exclude_none=True))
