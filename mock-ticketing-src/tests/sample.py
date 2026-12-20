"""A small SQLite database shared by both test files."""

import sqlite3

from app.store import COMMENT, DETAIL


def create(path: str) -> None:
    db = sqlite3.connect(path)
    db.execute(f"CREATE TABLE tickets ({DETAIL.replace('ticket_id', 'ticket_id PRIMARY KEY', 1)})")
    db.execute(f"CREATE TABLE ticket_comments ({COMMENT.replace('comment_id', 'comment_id INTEGER PRIMARY KEY')})")
    for n in range(1, 6):
        row = {
            "ticket_id": f"EX-{n}", "status": "open", "source": "match_job", "queue": "ap-clerks",
            "subject": f"Ticket {n}", "vendor_id": "V-001" if n < 4 else "V-002",
            "created_at": f"2026-11-0{n} 06:00:00", "updated_at": f"2026-11-0{n} 06:00:00", "description": "Match failed",
        }
        db.execute(f"INSERT INTO tickets ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})", list(row.values()))
    db.commit()
    db.close()


RESOLVE = {
    "status": "resolved", "cause": "price", "resolution": "short_pay", "resolution_reason": "Above contract price",
    "variance_usd": "120.50", "recommended_by": "a.rivera", "approved_by": "b.chen",
}
