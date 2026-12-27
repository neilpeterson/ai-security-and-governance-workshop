"""Run a query on the local ERP database, for working without Azure SQL. Standard library only.

    python3 query.py "SELECT * FROM agent.po_summary WHERE po_number = 'PO-7414'"

Opens out/erp.db, which generate.py creates, read-only.
"""

import sqlite3
import sys
from pathlib import Path

ERP = Path(__file__).resolve().parent / "out" / "erp.db"


def connect(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(":memory:", uri=True)
    db.execute("ATTACH ? AS agent", [f"{path.resolve().as_uri()}?mode=ro"])
    return db


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if not ERP.exists():
        sys.exit(f"{ERP} does not exist. Run generate.py first.")
    try:
        cursor = connect(ERP).execute(sys.argv[1])
        table = [[d[0] for d in cursor.description or []]] + [[str(v) for v in row] for row in cursor]
    except sqlite3.Error as error:
        sys.exit(f"Query failed: {error}")
    widths = [max(map(len, column)) for column in zip(*table)]
    for row in table:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())


if __name__ == "__main__":
    main()
