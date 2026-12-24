"""Steps 3 and 4 in code: check the extracted invoice, then calculate the variance.

Models never do this arithmetic. They receive the result as a fact.
"""

from decimal import Decimal

from .models import FREIGHT, ErpFacts, InvoiceFields, LineCheck, Role, Terms, Variance, money

APPROVAL_LIMIT = Decimal("10000")


def invoice_problems(invoice: InvoiceFields, erp: ErpFacts) -> list[str]:
    """Reasons a clerk must read this invoice by hand. Empty when every check passes."""
    record, problems = erp.invoice, []
    for name in ("invoice_number", "po_number", "vendor_id", "total"):
        read, expected = getattr(invoice, name), getattr(record, name)
        if read != expected:
            problems.append(f"{name} read from the invoice does not match the ERP ({expected}).")
    if not invoice.lines:
        problems.append("No invoice lines could be read.")
    for line in invoice.lines:
        if line.quantity <= 0 or line.unit_price < 0 or money(line.quantity * line.unit_price) != line.amount:
            problems.append("An invoice line's quantity times price does not equal its amount.")
    if invoice.total != sum((line.amount for line in invoice.lines), Decimal(0)):
        problems.append("The invoice lines do not add up to the total.")

    ordered = {line.item_code for line in erp.po_lines}
    rated = {r.item_code for r in erp.rates if r.effective_from <= record.invoice_date}
    codes = [line.item_code for line in invoice.lines]
    if len(codes) != len(set(codes)):
        problems.append("The invoice bills the same item on more than one line.")
    # Item codes are supplier text, so an unknown one is counted here and never repeated.
    unknown = [c for c in codes if c != FREIGHT and c not in ordered]
    if unknown:
        problems.append(f"{len(unknown)} invoice line(s) are for items that are not on the purchase order.")
    for code in sorted(ordered.intersection(codes) - rated):
        problems.append(f"Item {code} has no contract price in the rate card.")
    return problems


def find_duplicate(erp: ErpFacts) -> str | None:
    """Policy 6: same purchase order, receipt and amount as an earlier invoice."""
    for earlier in erp.earlier_invoices:
        if (earlier.vendor_id, earlier.receipt_number, earlier.total) == (
                erp.invoice.vendor_id, erp.invoice.receipt_number, erp.invoice.total):
            return earlier.invoice_number
    return None


def calculate(invoice: InvoiceFields, erp: ErpFacts, terms: Terms | None = None) -> Variance:
    """Compare what was billed with what was received at the contract price.

    Without `terms` this uses the rate card alone. With them it uses amended prices, and pays
    freight only where the contract allows it.
    """
    terms = terms or Terms()
    on_po = {line.item_code: line for line in erp.po_lines}
    rates = {r.item_code: r for r in erp.rates}
    received = {}
    for r in erp.receipts:
        received[r.item_code] = received.get(r.item_code, Decimal(0)) + r.qty_received

    checks, owed, payable, freight = [], Decimal(0), Decimal(0), Decimal(0)
    for line in invoice.lines:
        if line.item_code == FREIGHT:
            freight += line.amount
            continue
        rate = rates[line.item_code]
        price = terms.amended_prices.get(line.item_code, rate.contract_price)
        got = received.get(line.item_code, Decimal(0))
        price_ok = line.unit_price <= price * (1 + rate.price_tolerance_pct / 100)
        qty_ok = line.quantity <= got * (1 + rate.qty_tolerance_pct / 100)
        owed += money(got * price)
        payable += money((line.quantity if qty_ok else got) * (line.unit_price if price_ok else price))
        checks.append(LineCheck(
            item_code=line.item_code, description=on_po[line.item_code].description,
            billed_qty=line.quantity, received_qty=got, qty_tolerance_pct=rate.qty_tolerance_pct,
            billed_price=line.unit_price, contract_price=price, price_tolerance_pct=rate.price_tolerance_pct,
            price_over_pct=((line.unit_price / price - 1) * 100).quantize(Decimal("0.01")),
            price_within_tolerance=price_ok, qty_within_tolerance=qty_ok))

    duplicate = find_duplicate(erp)
    if duplicate:
        owed = payable = Decimal(0)
    elif terms.freight == "payable":
        owed, payable = owed + freight, payable + freight
    total = erp.invoice.total
    return Variance(variance_usd=total - owed, payable_usd=payable, credit_note_usd=total - payable,
                    freight_usd=freight, duplicate_of=duplicate, lines=checks)


def approver_role(erp: ErpFacts, variance: Variance) -> Role:
    """Policy 5 and 9. The limit applies to the size of the variance, whichever way it goes."""
    if erp.is_confidential or abs(variance.variance_usd) > APPROVAL_LIMIT:
        return Role.manager
    return Role.clerk
