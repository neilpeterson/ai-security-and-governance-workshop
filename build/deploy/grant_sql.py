"""Let a hosted agent's identity read the ERP's `agent` views, and nothing else.

    grant_sql.py <user name> <client ID>

Run by grant-access.ps1, signed in as the SQL administrator.
"""

import re
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "seed-data"))


def grant_agent(cursor, name: str, client_id: str) -> None:
    """Create the user from its client ID, as load.py does for the ticket API, so SQL needs no directory lookup."""
    if not re.fullmatch(r"[A-Za-z0-9-]+", name):
        raise ValueError(f"unexpected user name: {name}")
    sid = "0x" + uuid.UUID(client_id).bytes_le.hex()
    cursor.execute(f"DROP USER IF EXISTS [{name}]")
    cursor.execute(f"CREATE USER [{name}] WITH SID = {sid}, TYPE = E")
    cursor.execute(f"GRANT SELECT ON SCHEMA::agent TO [{name}]")


if __name__ == "__main__":
    from azure.identity import AzureCliCredential

    from load import connect

    connection = connect(AzureCliCredential())
    grant_agent(connection.cursor(), sys.argv[1], sys.argv[2])
    connection.commit()
    connection.close()
    print("Granted SELECT on the ERP's agent views")
