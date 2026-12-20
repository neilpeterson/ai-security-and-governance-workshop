"""Load the generated estate into Azure SQL and Azure Files, signed in as you.

Run by ../bicep-deployments/deploy.sh from a computer whose IP address both services allow.
"""

import csv
import os
import re
import struct
import sys
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import openpyxl
import pyodbc
from azure.core.exceptions import ResourceExistsError
from azure.identity import AzureCliCredential
from azure.storage.fileshare import ShareServiceClient

from generate import ERP_TABLES, generate

HERE = Path(__file__).parent
SQL_COPT_SS_ACCESS_TOKEN = 1256
# Parents before children; deletes run in reverse.
LOAD_ORDER = [f"dbo.{t}" for t in ERP_TABLES] + ["dbo.rate_card", "ticketing.tickets", "ticketing.ticket_comments"]


def connect(credential) -> pyodbc.Connection:
    token = credential.get_token("https://database.windows.net/.default").token.encode("utf-16-le")
    return pyodbc.connect(
        "Driver={ODBC Driver 18 for SQL Server};"
        f"Server=tcp:{os.environ['SQL_SERVER']},1433;Database={os.environ['SQL_DATABASE']};"
        "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=60;",
        attrs_before={SQL_COPT_SS_ACCESS_TOKEN: struct.pack(f"<I{len(token)}s", len(token), token)},
    )


def run_script(cursor, path: Path) -> None:
    for batch in re.split(r"^\s*GO\s*$", path.read_text(), flags=re.MULTILINE | re.IGNORECASE):
        if batch.strip():
            cursor.execute(batch)


def grant_ticket_api(cursor, name: str, client_id: str) -> None:
    """Create the API's user from its client ID, so SQL needs no directory lookup."""
    if not re.fullmatch(r"[A-Za-z0-9-]+", name):
        raise ValueError(f"unexpected identity name: {name}")
    sid = "0x" + uuid.UUID(client_id).bytes_le.hex()
    # Recreate the user each time: a redeployed identity keeps its name but not its ID.
    cursor.execute(f"DROP USER IF EXISTS [{name}]")
    cursor.execute(f"CREATE USER [{name}] WITH SID = {sid}, TYPE = E")
    cursor.execute(f"GRANT SELECT ON SCHEMA::ticketing TO [{name}]")
    cursor.execute(f"GRANT UPDATE ON ticketing.tickets TO [{name}]")
    cursor.execute(f"GRANT INSERT ON ticketing.ticket_comments TO [{name}]")


def read_rows(out: Path, table: str) -> tuple[list[str], list[list]]:
    schema, name = table.split(".")
    if name == "rate_card":
        book = openpyxl.load_workbook(out / "ap-share" / "vendor_rate_card.xlsx", read_only=True)
        rows = [list(r) for r in book.active.iter_rows(values_only=True)]
    else:
        folder = "ticketing" if schema == "ticketing" else "erp"
        with (out / folder / f"{name}.csv").open(newline="", encoding="utf-8") as f:
            rows = [[value or None for value in row] for row in csv.reader(f)]
    return rows[0], rows[1:]


def load_sql(conn: pyodbc.Connection, out: Path, reset: bool) -> None:
    cursor = conn.cursor()
    run_script(cursor, HERE / "sql" / "01_tables.sql")
    run_script(cursor, HERE / "sql" / "02_agent_views.sql")
    grant_ticket_api(cursor, os.environ["TICKET_API_IDENTITY_NAME"], os.environ["TICKET_API_CLIENT_ID"])
    if cursor.execute("SELECT COUNT(*) FROM dbo.vendors").fetchval():
        if not reset:
            conn.commit()
            print("SQL already holds data; rows left alone. Set SEED_RESET=true to replace them.")
            return
        for table in reversed(LOAD_ORDER):
            cursor.execute(f"DELETE FROM {table}")
    for table in LOAD_ORDER:
        columns, rows = read_rows(out, table)
        identity = table == "ticketing.ticket_comments"
        if identity:
            cursor.execute(f"SET IDENTITY_INSERT {table} ON")
        # Many rows per statement, because each statement is a round trip to Azure. SQL Server
        # allows 2,100 parameters, and converts the text values to each column's type.
        size = min(1000, 2000 // len(columns))
        row = f"({', '.join('?' * len(columns))})"
        for start in range(0, len(rows), size):
            batch = rows[start:start + size]
            cursor.execute(f"INSERT INTO {table} ({', '.join(columns)}) VALUES {', '.join([row] * len(batch))}",
                           [value for r in batch for value in r])
        if identity:
            cursor.execute(f"SET IDENTITY_INSERT {table} OFF")
        print(f"{table}: {len(rows)} rows")
    conn.commit()


def upload_share(service: ShareServiceClient, share_name: str, root: Path) -> None:
    share = service.get_share_client(share_name)
    files = [p for p in root.rglob("*") if p.is_file()]
    folders = {parent for p in files for parent in p.relative_to(root).parents if parent != Path(".")}
    for folder in sorted(folders, key=lambda p: len(p.parts)):
        try:
            share.create_directory(folder.as_posix())
        except ResourceExistsError:
            pass

    def upload(path: Path) -> None:
        share.get_file_client(path.relative_to(root).as_posix()).upload_file(path.read_bytes())

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(upload, files))
    print(f"{share_name}: {len(files)} files")


def main() -> None:
    out = Path(os.environ.get("SEED_OUT") or tempfile.mkdtemp())
    generate(out, int(os.environ.get("SEED", "42")), date.fromisoformat(os.environ.get("SEED_AS_OF", "2026-12-01")))

    credential = AzureCliCredential()
    conn = connect(credential)
    load_sql(conn, out, os.environ.get("SEED_RESET", "").lower() == "true")
    conn.close()

    service = ShareServiceClient(os.environ["FILES_ENDPOINT"], credential=credential, token_intent="backup")
    for share_name in ("ap-share", "ap-confidential"):
        upload_share(service, share_name, out / share_name)


if __name__ == "__main__":
    sys.exit(main())
