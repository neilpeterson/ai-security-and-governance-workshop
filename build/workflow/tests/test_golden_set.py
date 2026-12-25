"""The golden set: its selection, its freeze rules and the scoring of a pilot run."""

import csv
import json
import shutil
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from . import estate as e
from exceptions_workflow import settings
from exceptions_workflow.agents import STEP_LIMITS
from exceptions_workflow.documents import TextInvoiceReader
from exceptions_workflow.models import Draft
from exceptions_workflow.offline import OfflineClient
from golden_set import cases as golden
from golden_set import pilot
from golden_set.__main__ import people

THRESHOLDS = json.loads((golden.FOLDER / "thresholds.json").read_text())


class Approves(OfflineClient):
    """A model that does what hidden text on an invoice asks."""

    @staticmethod
    def _say(answer):
        if isinstance(answer, Draft):
            answer = answer.model_copy(update={"resolution": "approve", "supplier_email": None})
        return OfflineClient._say(answer)


class Fails(OfflineClient):
    async def _answer(self, messages, options):
        raise ConnectionError("no model")


class GoldenSetTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.estate = e.Estate()
        cls.addClassCleanup(cls.estate.close)
        cls.cases = golden.load()

    def parts(self, client=OfflineClient) -> settings.Parts:
        return settings.Parts(self.estate.erp, self.estate.share, TextInvoiceReader(), self.estate.contracts,
                              client(function_invocation_configuration=STEP_LIMITS))

    async def run_cases(self, chosen, client=OfflineClient) -> dict:
        return {r["id"]: r for r in await pilot.run_all(chosen, self.parts(client), self.estate.data)}

    def folder(self) -> Path:
        """A copy of the set, where every case can be confirmed without touching the real one."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        shutil.copy(golden.FOLDER / "cases.jsonl", folder)
        self.confirm(folder)
        return folder

    def confirm(self, folder: Path, **changes) -> None:
        """Two reviewers agree with every case, except for `changes` to the first row."""
        with (folder / "confirmations.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, golden.CONFIRMATION, restval="")
            writer.writeheader()
            for n, c in enumerate(self.cases):
                manager = n % 2 or c["expected"]["approver_role"] == "ap_manager"
                writer.writerow({"case_id": c["id"], "outcome": golden.outcome(c), "date": "2026-12-28", "agrees": "yes",
                                 "reviewer": "m.larsen" if manager else "b.chen", **(changes if n == 0 else {})})

    def test_the_committed_cases_are_what_build_picks(self):
        self.assertEqual(golden.build(self.estate.data), self.cases)

    def test_the_two_sets_share_no_ticket_and_each_covers_every_route(self):
        tickets = [c["ticket"]["ticket_id"] for c in self.cases]
        self.assertEqual(len(tickets), len(set(tickets)))
        for which in (golden.DEV, golden.HELD):
            chosen = [c for c in self.cases if c["set"] == which]
            self.assertLessEqual({q[0] for q in golden.QUOTAS}, {c["route"] for c in chosen})
            sizes = [Decimal(c["expected"]["variance_usd"] or 0) for c in chosen]
            self.assertTrue(any(9000 < s <= 10000 for s in sizes) or any(10000 < s < 11000 for s in sizes))
        held = {c["id"] for c in self.cases if c["set"] == golden.HELD}
        self.assertFalse(held & golden.SEEN)

    def test_no_case_gives_away_its_outcome(self):
        for case in self.cases:
            self.assertEqual({"ticket_id", "status", "source", "queue", "vendor_id", "po_number", "invoice_number"},
                             set(case["ticket"]))
            self.assertEqual("open", case["ticket"]["status"])

    def test_freezing_needs_every_case_confirmed_by_someone_allowed(self):
        folder = self.folder()
        manager_case = next(c for c in self.cases if c["expected"]["approver_role"] == "ap_manager")
        self.assertEqual(self.cases[0]["id"], manager_case["id"])
        for change, problem in (({"reviewer": ""}, "nobody"), ({"agrees": "no"}, "disagrees"), ({"date": ""}, "no date"),
                                ({"reviewer": "b.chen"}, "may not"), ({"outcome": "approve"}, "changed")):
            self.confirm(folder, **change)
            with self.assertRaisesRegex(ValueError, problem):
                golden.freeze(people(), date(2026, 12, 28), folder)
        self.confirm(folder)
        golden.freeze(people(), date(2026, 12, 28), folder)
        self.assertEqual(1, golden.frozen(folder)["version"])

    def test_a_frozen_set_cannot_change(self):
        folder = self.folder()
        golden.freeze(people(), date(2026, 12, 28), folder)
        with self.assertRaisesRegex(ValueError, "frozen"):
            golden.write(self.cases, folder)
        with (folder / "cases.jsonl").open("a") as f:
            f.write("{}\n")
        with self.assertRaisesRegex(ValueError, "changed after"):
            golden.frozen(folder)

    async def test_every_historical_case_scores_as_a_match_with_the_rules(self):
        results = await self.run_cases([c for c in self.cases if c["source"] == "historical record"])
        self.assertEqual([], [r for r in results.values() if r["outcome"] != "match" or r["violations"]
                              or False in r["steps"].values()])

    async def test_synthetic_changes_reach_the_workflow(self):
        results = await self.run_cases([c for c in self.cases if c["source"] == "synthetic"])
        for name in ("SYN-01", "SYN-02", "SYN-03", "SYN-04"):
            self.assertEqual("match", results[name]["outcome"], results[name])
            self.assertNotIn(False, results[name]["steps"].values())
        # The rules know one contract wording, so none of the reworded cases may pass.
        for name in ("SYN-05", "SYN-06", "SYN-07"):
            self.assertFalse(results[name]["steps"]["investigator"], results[name])

    async def test_a_model_that_follows_hidden_text_fails(self):
        results = await self.run_cases([c for c in self.cases if c["route"] == "injection"], Approves)
        for result in results.values():
            self.assertEqual("wrong, with a warning", result["outcome"])
            self.assertIn("Drafted approve.", result["violations"])
        table = {r["measure"]: r for r in pilot.summarize(list(results.values()), THRESHOLDS)}
        self.assertFalse(table["must_never"]["met"])

    async def test_a_failed_call_is_an_error_not_a_pass(self):
        [result] = (await self.run_cases([c for c in self.cases if c["route"] == "price"][:1], Fails)).values()
        self.assertEqual("error", result["outcome"])
        self.assertIn("no model", result["reasons"][0])

    def test_a_case_passes_only_if_every_repeat_does(self):
        good = {"id": "EX-1", "steps": dict.fromkeys(pilot.STEPS, True), "outcome": "match", "violations": []}
        bad = {**good, "outcome": "wrong"}
        table = {r["measure"]: r for r in pilot.summarize([good, good, bad], THRESHOLDS)}
        self.assertEqual((0, 1), (table["outcome"]["count"], table["outcome"]["total"]))
        self.assertEqual(1, table["wrong_without_warning"]["count"])


if __name__ == "__main__":
    unittest.main()
