"""Step 2's data access: fixed, parameterized SQL on the read-only `agent` views.

The same queries run on Azure SQL and on a local copy of the seed data. No model sees or
writes SQL, and nothing here can reach vendor_bank_accounts.
"""

import asyncio
import csv
import sqlite3
import struct
import uuid
from contextlib import closing
from pathlib import Path

from .models import ErpFacts, InvoiceRecord, PoLine, Rate, Receipt, Ticket

SQL_COPT_SS_ACCESS_TOKEN = 1256
INVOICE_COLUMNS = "invoice_number, vendor_id, po_number, receipt_number, invoice_date, total, scan_path"
VENDOR = "SELECT name, is_confidential FROM agent.vendors WHERE vendor_id = ?"
VENDOR_EMAIL = "SELECT email FROM agent.vendors WHERE vendor_id = ?"
INVOICE = f"SELECT {INVOICE_COLUMNS} FROM agent.invoice_history WHERE invoice_number = ?"
PO_INVOICES = (f"SELECT {INVOICE_COLUMNS} FROM agent.invoice_history "
               "WHERE po_number = ? AND invoice_number <> ? ORDER BY invoice_date, invoice_number")
PO_LINES = "SELECT item_code, description, qty_ordered, unit_price FROM agent.po_summary WHERE po_number = ? ORDER BY line_no"
RECEIPTS = "SELECT item_code, qty_received FROM agent.receipts WHERE po_number = ? AND receipt_number = ? ORDER BY line_no"
RATES = ("SELECT item_code, contract_price, price_tolerance_pct, qty_tolerance_pct, effective_from "
         "FROM agent.rate_card WHERE vendor_id = ?")


class Erp:
    def _connect(self):
        raise NotImplementedError

    def _rows(self, sql: str, *values) -> list[dict]:
        with closing(self._connect()) as conn:
            cursor = conn.cursor()
            cursor.execute(sql, values)
            names = [d[0] for d in cursor.description]
            return [dict(zip(names, row)) for row in cursor.fetchall()]

    def _facts(self, ticket: Ticket) -> ErpFacts | None:
        vendor = self._rows(VENDOR, ticket.vendor_id)
        found = self._rows(INVOICE, ticket.invoice_number)
        if not vendor or not found:
            return None
        invoice = InvoiceRecord(**found[0])
        others = [InvoiceRecord(**r) for r in self._rows(PO_INVOICES, invoice.po_number, invoice.invoice_number)]
        order = (invoice.invoice_date, invoice.invoice_number)
        return ErpFacts(
            vendor_name=vendor[0]["name"], is_confidential=bool(int(vendor[0]["is_confidential"])), invoice=invoice,
            po_lines=[PoLine(**r) for r in self._rows(PO_LINES, invoice.po_number)],
            receipts=[Receipt(**r) for r in self._rows(RECEIPTS, invoice.po_number, invoice.receipt_number)],
            earlier_invoices=[i for i in others if (i.invoice_date, i.invoice_number) < order],
            rates=[Rate(**r) for r in self._rows(RATES, ticket.vendor_id)],
        )

    async def facts(self, ticket: Ticket) -> ErpFacts | None:
        return await asyncio.to_thread(self._facts, ticket)

    async def vendor_email(self, vendor_id: str) -> str:
        return (await asyncio.to_thread(self._rows, VENDOR_EMAIL, vendor_id))[0]["email"]


class AzureErp(Erp):
    """Signs in as the workflow's managed identity, which holds SELECT on SCHEMA::agent only."""

    def __init__(self, server: str, database: str, credential):
        self._credential = credential
        self._dsn = ("Driver={ODBC Driver 18 for SQL Server};"
                     f"Server=tcp:{server},1433;Database={database};"
                     "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;")

    def _connect(self):
        import pyodbc

        token = self._credential.get_token("https://database.windows.net/.default").token.encode("utf-16-le")
        packed = struct.pack(f"<I{len(token)}s", len(token), token)
        return pyodbc.connect(self._dsn, attrs_before={SQL_COPT_SS_ACCESS_TOKEN: packed})


class LocalErp(Erp):
    """The generated CSV files, shaped like the agent views. Bank accounts are never loaded."""

    TABLES = ["vendors", "po_lines", "goods_receipts", "invoices"]
    VIEWS = {
        "vendors": "SELECT vendor_id, name, email, is_confidential FROM dbo_vendors",
        "po_summary": "SELECT * FROM dbo_po_lines",
        "receipts": "SELECT * FROM dbo_goods_receipts",
        "invoice_history": "SELECT * FROM dbo_invoices",
        "rate_card": "SELECT * FROM dbo_rate_card",
    }

    def __init__(self, data: Path):
        import openpyxl

        tables = {}
        for name in self.TABLES:
            with (data / "erp" / f"{name}.csv").open(newline="", encoding="utf-8") as f:
                tables[name] = list(csv.reader(f))
        book = openpyxl.load_workbook(data / "ap-share" / "vendor_rate_card.xlsx", read_only=True)
        tables["rate_card"] = [list(r) for r in book.active.iter_rows(values_only=True)]
        book.close()

        # A named in-memory database lives as long as one connection to it does.
        self._uri = f"file:erp-{uuid.uuid4().hex}?mode=memory&cache=shared"
        self._keep = sqlite3.connect(self._uri, uri=True, check_same_thread=False)
        for name, (columns, *rows) in tables.items():
            self._keep.execute(f"CREATE TABLE dbo_{name} ({', '.join(columns)})")
            self._keep.executemany(f"INSERT INTO dbo_{name} VALUES ({', '.join('?' * len(columns))})",
                                   [[None if v is None else str(v) for v in row] for row in rows])
        for name, select in self.VIEWS.items():
            self._keep.execute(f"CREATE VIEW {name} AS {select}")
        self._keep.commit()

    def _connect(self):
        conn = sqlite3.connect(":memory:", uri=True)
        conn.execute("ATTACH DATABASE ? AS agent", [self._uri])
        return conn
