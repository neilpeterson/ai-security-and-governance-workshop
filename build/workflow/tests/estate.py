"""A generated estate, the real ticket API over it, and the workflow with the offline model."""

import csv
import sys
import tempfile
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parents[3]
sys.path += [str(REPO / "seed-data"), str(REPO / "mock-ticketing-src")]

from app.main import app, get_store  # noqa: E402
from app.store import SqliteStore  # noqa: E402
from generate import generate, write_sqlite  # noqa: E402

from exceptions_workflow import settings  # noqa: E402
from exceptions_workflow.agents import STEP_LIMITS  # noqa: E402
from exceptions_workflow.documents import LocalContractSearch, LocalShare, TextInvoiceReader  # noqa: E402
from exceptions_workflow.erp import LocalErp  # noqa: E402
from exceptions_workflow.models import Person, Role  # noqa: E402
from exceptions_workflow.offline import OfflineClient  # noqa: E402

CLERK = Person(name="b.chen", role=Role.clerk, sign_in="b.chen@northwindtraders.example")
MANAGER = Person(name="m.larsen", role=Role.manager, sign_in="m.larsen@northwindtraders.example")


class Estate:
    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.data = self.root / "out"
        est = generate(self.data, 42, date(2026, 12, 1))
        self.db = self.root / "tickets.db"
        write_sqlite(self.db, est)
        app.dependency_overrides[get_store] = lambda: SqliteStore(str(self.db))
        with (self.data / "answer_key" / "exceptions.csv").open(newline="") as f:
            self.answers = list(csv.DictReader(f))
        self.open = defaultdict(list)
        for a in self.answers:
            if a["state"] == "open":
                self.open[a["kind"]].append(a)
        self.erp = LocalErp(self.data)
        self.contracts = LocalContractSearch(self.data)
        self.share = LocalShare(self.data / "ap-share")

    def first(self, kind: str, role: str = "ap_clerk") -> dict:
        """The first open exception of a kind. Tests that write each use a different kind or index."""
        return next(a for a in self.open[kind] if a["approver_role"] == role)

    def http(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://tickets")

    def service(self, http, state: Path, client=None, **parts):
        """A new service, as after a restart, over whatever is already in the state folder."""
        chosen = {"erp": self.erp, "share": self.share, "reader": TextInvoiceReader(), "contracts": self.contracts,
                  "client": client or OfflineClient(function_invocation_configuration=STEP_LIMITS)} | parts
        return settings.service(settings.Parts(**chosen), http, state)

    def close(self):
        app.dependency_overrides.clear()
        self._tmp.cleanup()


def dollars(value) -> Decimal:
    return Decimal(value).quantize(Decimal("0.01"))
