"""Needs requirements-dev.txt. Run from mock-ticketing-src: python -m unittest discover -t . tests"""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app, get_store
from app.store import SqliteStore
from tests.sample import RESOLVE, create


class ApiTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = str(Path(tmp.name) / "t.db")
        create(path)
        app.dependency_overrides[get_store] = lambda: SqliteStore(path)
        self.addCleanup(app.dependency_overrides.clear)
        self.client = TestClient(app)

    def test_list_and_get(self):
        page = self.client.get("/tickets", params={"status": "open", "limit": 2}).json()
        self.assertEqual((5, 2), (page["total"], len(page["items"])))
        self.assertEqual([], self.client.get("/tickets/EX-1").json()["comments"])

    def test_errors(self):
        self.assertEqual(404, self.client.get("/tickets/EX-999").status_code)
        self.assertEqual(422, self.client.get("/tickets/nope").status_code)
        self.assertEqual(422, self.client.get("/tickets", params={"status": "bogus"}).status_code)

    def test_comment(self):
        r = self.client.post("/tickets/EX-1/comments", json={"author": "a.rivera", "body": "Checked"})
        self.assertEqual(201, r.status_code)
        self.assertEqual("Checked", self.client.get("/tickets/EX-1").json()["comments"][0]["body"])

    def test_resolve_rules(self):
        url = "/tickets/EX-1/status"
        self.assertEqual(422, self.client.put(url, json={"status": "resolved"}).status_code)
        self.assertEqual(422, self.client.put(url, json=RESOLVE | {"approved_by": "A.Rivera"}).status_code)
        self.assertEqual(422, self.client.put(url, json={"status": "open", "resolution": "approve"}).status_code)
        self.assertEqual(200, self.client.put(url, json=RESOLVE).status_code)
        self.assertEqual(409, self.client.put(url, json={"status": "open"}).status_code)

    def test_openapi_operations(self):
        spec = self.client.get("/openapi.json").json()
        ids = {op["operationId"] for path in spec["paths"].values() for op in path.values()}
        self.assertEqual({"listTickets", "getTicket", "addTicketComment", "setTicketStatus"}, ids)


if __name__ == "__main__":
    unittest.main()
