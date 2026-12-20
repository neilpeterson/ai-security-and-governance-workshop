"""Needs no packages. Run from mock-ticketing-src: python -m unittest discover -t . tests"""

import tempfile
import unittest
from pathlib import Path

from app.store import AlreadyResolved, NotFound, SqliteStore
from tests.sample import RESOLVE, create


class StoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = str(Path(tmp.name) / "t.db")
        create(path)
        self.store = SqliteStore(path)

    def test_list_filters_and_pages(self):
        page = self.store.list_tickets({"vendor_id": "V-001", "status": None}, 2, 1)
        self.assertEqual(3, page["total"])
        self.assertEqual(["EX-2", "EX-1"], [t["ticket_id"] for t in page["items"]])

    def test_filter_values_are_parameters(self):
        self.assertEqual(0, self.store.list_tickets({"vendor_id": "x' OR '1'='1"}, 10, 0)["total"])

    def test_comment_is_saved(self):
        added = self.store.add_comment("EX-1", "a.rivera", "Checked the PO")
        self.assertEqual([added], self.store.get_ticket("EX-1")["comments"])

    def test_resolved_is_final(self):
        ticket = self.store.set_status("EX-1", RESOLVE)
        self.assertEqual(("resolved", "b.chen"), (ticket["status"], ticket["approved_by"]))
        self.assertIsNotNone(ticket["resolved_at"])
        with self.assertRaises(AlreadyResolved):
            self.store.set_status("EX-1", {"status": "open"})
        self.assertEqual("resolved", self.store.get_ticket("EX-1")["status"])

    def test_missing_ticket(self):
        for call in (lambda: self.store.get_ticket("EX-9"), lambda: self.store.add_comment("EX-9", "a", "b"),
                     lambda: self.store.set_status("EX-9", {"status": "open"})):
            self.assertRaises(NotFound, call)


if __name__ == "__main__":
    unittest.main()
