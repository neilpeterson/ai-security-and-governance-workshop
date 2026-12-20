"""Ticket storage: Azure SQL when deployed, SQLite for local runs and tests.

Both use the same queries. SQLite attaches its file as `ticketing` so that the
schema-qualified names resolve in either engine.
"""

import os
import sqlite3
import struct
from contextlib import contextmanager
from datetime import datetime, timezone

SUMMARY = ("ticket_id, status, source, queue, subject, vendor_id, po_number, invoice_number, "
           "created_at, updated_at")
DETAIL = SUMMARY + (", description, resolved_at, cause, resolution, resolution_reason, variance_usd, "
                    "recommended_by, approved_by, handling_minutes")
COMMENT = "comment_id, ticket_id, author, body, created_at"
SQL_COPT_SS_ACCESS_TOKEN = 1256


class NotFound(Exception):
    pass


class AlreadyResolved(Exception):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


class Store:
    page_sql = "OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
    insert_comment_sql = (
        "INSERT INTO ticketing.ticket_comments (ticket_id, author, body, created_at) "
        f"OUTPUT {', '.join('inserted.' + c for c in COMMENT.split(', '))} VALUES (?, ?, ?, ?)")

    def _connect(self):
        raise NotImplementedError

    @contextmanager
    def _cursor(self):
        conn = self._connect()
        try:
            yield conn.cursor()
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _rows(cursor) -> list[dict]:
        names = [d[0] for d in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]

    def list_tickets(self, filters: dict, limit: int, offset: int) -> dict:
        # Column names come from the API's own parameters, never from the caller.
        active = {k: v for k, v in filters.items() if v is not None}
        where = " WHERE " + " AND ".join(f"{k} = ?" for k in active) if active else ""
        values = [str(v) for v in active.values()]
        with self._cursor() as cur:
            total = cur.execute(f"SELECT COUNT(*) FROM ticketing.tickets{where}", values).fetchone()[0]
            cur.execute(
                f"SELECT {SUMMARY} FROM ticketing.tickets{where} ORDER BY created_at DESC, ticket_id {self.page_sql}",
                [*values, offset, limit])
            return {"total": total, "items": self._rows(cur)}

    def _ticket(self, cur, ticket_id: str) -> dict:
        cur.execute(f"SELECT {DETAIL} FROM ticketing.tickets WHERE ticket_id = ?", [ticket_id])
        rows = self._rows(cur)
        if not rows:
            raise NotFound(ticket_id)
        return rows[0]

    def get_ticket(self, ticket_id: str) -> dict:
        with self._cursor() as cur:
            ticket = self._ticket(cur, ticket_id)
            cur.execute(
                f"SELECT {COMMENT} FROM ticketing.ticket_comments WHERE ticket_id = ? ORDER BY comment_id", [ticket_id])
            return ticket | {"comments": self._rows(cur)}

    def add_comment(self, ticket_id: str, author: str, body: str) -> dict:
        with self._cursor() as cur:
            self._ticket(cur, ticket_id)
            cur.execute(self.insert_comment_sql, [ticket_id, author, body, _now()])
            return self._rows(cur)[0]

    def set_status(self, ticket_id: str, change: dict) -> dict:
        now = _now()
        values = change | {"updated_at": now}
        if change["status"] == "resolved":
            values["resolved_at"] = now
        with self._cursor() as cur:
            # The status check is part of the update, so two approvals cannot both win.
            cur.execute(
                f"UPDATE ticketing.tickets SET {', '.join(f'{k} = ?' for k in values)} "
                "WHERE ticket_id = ? AND status <> 'resolved'", [*values.values(), ticket_id])
            changed = cur.rowcount
            ticket = self._ticket(cur, ticket_id)
            if not changed:
                raise AlreadyResolved(ticket_id)
            return ticket


class SqliteStore(Store):
    page_sql = "LIMIT ?, ?"  # offset, then count
    insert_comment_sql = (
        "INSERT INTO ticketing.ticket_comments (ticket_id, author, body, created_at) "
        f"VALUES (?, ?, ?, ?) RETURNING {COMMENT}")

    def __init__(self, path: str):
        self.path = path

    def _connect(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("ATTACH DATABASE ? AS ticketing", [self.path])
        return conn


class AzureSqlStore(Store):
    def __init__(self, server: str, database: str):
        import pyodbc
        from azure.identity import DefaultAzureCredential

        self._pyodbc = pyodbc
        self._credential = DefaultAzureCredential()
        self._dsn = ("Driver={ODBC Driver 18 for SQL Server};"
                     f"Server=tcp:{server},1433;Database={database};"
                     "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;")

    def _connect(self):
        token = self._credential.get_token("https://database.windows.net/.default").token.encode("utf-16-le")
        packed = struct.pack(f"<I{len(token)}s", len(token), token)
        return self._pyodbc.connect(self._dsn, attrs_before={SQL_COPT_SS_ACCESS_TOKEN: packed})


def from_environment() -> Store:
    if path := os.environ.get("TICKETS_SQLITE"):
        return SqliteStore(path)
    return AzureSqlStore(os.environ["SQL_SERVER"], os.environ["SQL_DATABASE"])
