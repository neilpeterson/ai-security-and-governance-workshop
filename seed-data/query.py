"""Run a query on a local copy of the `agent` views, for working without Azure SQL. Standard library only.

    python3 query.py "SELECT * FROM agent.po_summary WHERE po_number = 'PO-7414'"

Rebuilds the default data in memory each time, so it matches generate.py run with its default seed and date.
"""

import sqlite3
import sys

from northwind.model import Estate, build

# Columns from sql/02_agent_views.sql.
PO = ["po_number", "vendor_id", "order_date", "status"]
LINE = ["line_no", "item_code", "description", "qty_ordered", "unit_price"]
VIEWS = {
    "vendors": ["vendor_id", "name", "email", "is_confidential"],
    "po_summary": PO + LINE,
    "receipts": ["receipt_number", "po_number", "line_no", "item_code", "qty_received", "received_on"],
    "invoice_history": ["invoice_number", "vendor_id", "po_number", "receipt_number", "invoice_date",
                        "total", "match_status", "payment_status", "scan_path"],
    "rate_card": ["vendor_id", "item_code", "description", "contract_price",
                  "price_tolerance_pct", "qty_tolerance_pct", "effective_from"],
}


def connect(est: Estate) -> sqlite3.Connection:
    orders = {po["po_number"]: po for po in est.purchase_orders}
    rows = {
        "vendors": est.vendors,
        "po_summary": [orders[line["po_number"]] | line for line in est.po_lines],
        "receipts": est.goods_receipts,
        "invoice_history": est.invoices,
        "rate_card": est.rate_card,
    }
    db = sqlite3.connect(":memory:")
    db.execute("ATTACH ':memory:' AS agent")
    for view, columns in VIEWS.items():
        db.execute(f"CREATE TABLE agent.{view} ({', '.join(columns)})")
        db.executemany(
            f"INSERT INTO agent.{view} VALUES ({', '.join('?' * len(columns))})",
            [[_plain(row[c]) for c in columns] for row in rows[view]],
        )
    return db


def _plain(value):
    if hasattr(value, "quantize"):
        return float(value)
    return value.isoformat() if hasattr(value, "isoformat") else value


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        cursor = connect(build()).execute(sys.argv[1])
    except sqlite3.Error as error:
        sys.exit(f"Query failed: {error}")
    table = [[d[0] for d in cursor.description or []]] + [[str(v) for v in row] for row in cursor]
    widths = [max(map(len, column)) for column in zip(*table)]
    for row in table:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())


if __name__ == "__main__":
    main()
