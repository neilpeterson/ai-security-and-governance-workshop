from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class Status(StrEnum):
    open = "open"
    in_progress = "in_progress"
    pending_approval = "pending_approval"
    resolved = "resolved"


class Cause(StrEnum):
    price = "price"
    quantity = "quantity"
    duplicate = "duplicate"
    contract_change = "contract_change"
    other = "other"


class Resolution(StrEnum):
    approve = "approve"
    short_pay = "short_pay"
    reject = "reject"
    escalate = "escalate"


class Comment(BaseModel):
    comment_id: int
    ticket_id: str
    author: str
    body: str
    created_at: datetime


class NewComment(BaseModel):
    author: str = Field(min_length=1, max_length=100)
    body: str = Field(min_length=1, max_length=4000)


class TicketSummary(BaseModel):
    ticket_id: str
    status: Status
    source: str
    queue: str
    subject: str
    vendor_id: str
    po_number: str | None
    invoice_number: str | None
    created_at: datetime
    updated_at: datetime


class Ticket(TicketSummary):
    description: str
    resolved_at: datetime | None
    cause: Cause | None
    resolution: Resolution | None
    resolution_reason: str | None
    variance_usd: Decimal | None
    recommended_by: str | None
    approved_by: str | None
    handling_minutes: int | None


class TicketDetail(Ticket):
    comments: list[Comment]


class TicketPage(BaseModel):
    total: int
    items: list[TicketSummary]


class StatusChange(BaseModel):
    """Resolving a ticket records who recommended the outcome and who approved it."""

    status: Status
    cause: Cause | None = None
    resolution: Resolution | None = None
    resolution_reason: str | None = Field(default=None, max_length=1000)
    variance_usd: Decimal | None = Field(default=None, max_digits=14, decimal_places=2)
    recommended_by: str | None = Field(default=None, max_length=100)
    approved_by: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def check_resolution(self):
        outcome = [self.cause, self.resolution, self.resolution_reason, self.recommended_by, self.approved_by]
        if self.status is Status.resolved:
            if not all(outcome):
                raise ValueError(
                    "resolving needs cause, resolution, resolution_reason, recommended_by and approved_by")
            if self.recommended_by.strip().lower() == self.approved_by.strip().lower():
                raise ValueError("recommended_by and approved_by must be different")
        elif any(outcome) or self.variance_usd is not None:
            raise ValueError("outcome fields are only valid when status is resolved")
        return self
