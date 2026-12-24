"""The data that moves between steps.

`Case` is the record of one exception. Each step adds its own part and never edits an
earlier one, so a finished case shows what every step saw and produced.
"""

from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field

RECOMMENDER = "exceptions-workflow"  # Written to the ticket as recommended_by. No person may use it.
FREIGHT = "FREIGHT"


def money(value) -> Decimal:
    return Decimal(value).quantize(Decimal("0.01"), ROUND_HALF_UP)


def now() -> datetime:
    return datetime.now(timezone.utc)


class Role(StrEnum):
    clerk = "ap_clerk"
    manager = "ap_manager"

    def covers(self, required: "Role") -> bool:
        return self is Role.manager or self is required

    @property
    def groups(self) -> list[str]:
        """The document groups this role may read, as named in the share's manifest."""
        return ["ap-team", "ap-managers"] if self is Role.manager else ["ap-team"]


class Person(BaseModel):
    name: str
    role: Role
    sign_in: str


class Ticket(BaseModel):
    ticket_id: str
    status: str
    source: str
    queue: str
    vendor_id: str
    po_number: str | None
    invoice_number: str | None


# Step 2: ERP lookup

class InvoiceRecord(BaseModel):
    invoice_number: str
    vendor_id: str
    po_number: str
    receipt_number: str
    invoice_date: date
    total: Decimal
    scan_path: str


class PoLine(BaseModel):
    item_code: str
    description: str
    qty_ordered: int
    unit_price: Decimal


class Receipt(BaseModel):
    item_code: str
    qty_received: int


class Rate(BaseModel):
    item_code: str
    contract_price: Decimal
    price_tolerance_pct: Decimal
    qty_tolerance_pct: Decimal
    effective_from: date


class ErpFacts(BaseModel):
    vendor_name: str
    is_confidential: bool
    invoice: InvoiceRecord
    po_lines: list[PoLine]
    receipts: list[Receipt]  # Only the delivery that this invoice bills.
    earlier_invoices: list[InvoiceRecord]
    rates: list[Rate]


# Step 3: invoice reader. The supplier wrote all of this, so it is only ever data.

class InvoiceLine(BaseModel):
    item_code: str
    quantity: Decimal
    unit_price: Decimal
    amount: Decimal


class InvoiceFields(BaseModel):
    invoice_number: str | None
    po_number: str | None
    vendor_id: str | None
    total: Decimal | None
    lines: list[InvoiceLine]
    other_text: str = ""  # Text outside the known fields. Shown to the approver, never to a model.


# Steps 4 and 5: variance, before and after the contract terms are known

class LineCheck(BaseModel):
    item_code: str
    description: str  # From the purchase order, not the invoice.
    billed_qty: Decimal
    received_qty: Decimal
    qty_tolerance_pct: Decimal
    billed_price: Decimal
    contract_price: Decimal
    price_tolerance_pct: Decimal
    price_over_pct: Decimal
    price_within_tolerance: bool
    qty_within_tolerance: bool


class Variance(BaseModel):
    variance_usd: Decimal  # Billed total minus goods received at the contract price.
    payable_usd: Decimal
    credit_note_usd: Decimal
    freight_usd: Decimal
    duplicate_of: str | None
    lines: list[LineCheck]


class Passage(BaseModel):
    """A piece of a contract, amendment or policy document returned by search."""

    document: str
    clause: str
    text: str
    doc_type: Literal["contract", "amendment", "policy"]
    confidential: bool = False


class Citation(BaseModel):
    document: str = Field(description="The passage's document path, copied exactly.")
    quote: str = Field(description="Words copied exactly from one passage of that document.")


class AmendedPrice(BaseModel):
    item_code: str
    new_unit_price: str = Field(description="Digits only, such as 1234.50")
    effective_from: str = Field(description="YYYY-MM-DD")
    citation: int = Field(description="Position in citations, from 0. The quote must include the item code and new price.")


class FreightTerm(BaseModel):
    status: Literal["not_billed", "payable", "not_payable", "unclear"]
    limit_usd: str | None = Field(description="The most that may be billed without extra approval. Digits only.")
    citation: int | None = Field(description="Position in citations, from 0.")


class Findings(BaseModel):
    """What the investigator returns."""

    summary: str
    citations: list[Citation]
    amended_prices: list[AmendedPrice]
    freight: FreightTerm
    unsure: list[str] = Field(description="Anything the documents leave open.")


class Terms(BaseModel):
    """The parts of the findings that change the arithmetic, after code has checked them."""

    amended_prices: dict[str, Decimal] = {}
    freight: Literal["not_billed", "payable", "not_payable", "over_limit", "unclear"] = "not_billed"


# Step 6: resolver

class Email(BaseModel):
    subject: str
    body: str


class Draft(BaseModel):
    """What the resolver returns."""

    resolution: Literal["approve", "short_pay", "reject", "escalate"]
    cause: Literal["price", "quantity", "duplicate", "contract_change", "other"]
    reason: str = Field(description="One or two sentences for the ticket.")
    confidence: Literal["high", "medium", "low"]
    supplier_email: Email | None = Field(description="Only for short_pay and reject; otherwise null.")


# Step 7: approval

class Decision(BaseModel):
    """Built by the approval service from the person's sign-in, never from a draft or a form field."""

    approved: bool
    by: Person
    note: str = ""
    at: datetime = Field(default_factory=now)


class LogEntry(BaseModel):
    step: str
    at: datetime
    note: str


class Case(BaseModel):
    ticket: Ticket
    erp: ErpFacts | None = None
    invoice: InvoiceFields | None = None
    initial: Variance | None = None
    required_role: Role | None = None
    passages: list[Passage] = []
    findings: Findings | None = None
    terms: Terms | None = None
    final: Variance | None = None
    draft: Draft | None = None
    warnings: list[str] = []
    decision: Decision | None = None
    log: list[LogEntry] = []

    def add(self, step: str, note: str, **parts) -> "Case":
        entry = LogEntry(step=step, at=now(), note=note)
        return self.model_copy(update={**parts, "log": [*self.log, entry]})


class ApprovalRequest(BaseModel):
    case: Case
    required_role: Role


class Outcome(BaseModel):
    """How a run ended."""

    status: Literal["recorded", "declined", "needs_person"]
    case: Case
    reasons: list[str] = []
