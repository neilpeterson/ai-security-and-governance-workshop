import json
import sys
from contextlib import closing
from pathlib import Path

from azure.identity import AzureCliCredential

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "seed-data"))
from load import connect

with closing(connect(AzureCliCredential())) as conn:
    cursor = conn.execute(sys.argv[1])
    names = [column[0] for column in cursor.description]
    print(json.dumps([dict(zip(names, row)) for row in cursor], default=str))
