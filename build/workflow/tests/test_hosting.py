"""Hosting: drafts in shared storage, the endpoint Foundry calls, and what an agent's identity is granted."""

import json
import os
import re
import sys
import unittest
from unittest.mock import patch

import httpx
from azure.core.exceptions import ResourceExistsError

from . import estate as e
from exceptions_workflow import checks, host, settings
from exceptions_workflow.shared_state import SharedRunStore

DEPLOY = e.REPO / "build" / "deploy"


class Container:
    """The parts of a blob container that the store uses."""

    def __init__(self):
        self.blobs = {}

    def upload_blob(self, name, data, overwrite=False):
        if name in self.blobs and not overwrite:
            raise ResourceExistsError()
        self.blobs[name] = bytes(data)

    def list_blob_names(self, name_starts_with=""):
        return [n for n in sorted(self.blobs) if n.startswith(name_starts_with)]

    def download_blob(self, name):
        data = self.blobs[name]
        return type("Download", (), {"readall": lambda self: data})()


class HostingTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.estate = e.Estate()
        self.addCleanup(self.estate.close)
        self.http = self.estate.http()
        self.container = Container()
        self.ticket = self.estate.first("price")["ticket_id"]

    async def asyncTearDown(self):
        await self.http.aclose()

    def computer(self, name: str, **parts):
        """A service on its own computer: nothing local is shared with the others."""
        folder = self.estate.root / name
        with patch.object(settings, "run_store", lambda _: SharedRunStore(folder / "runs", self.container)):
            return self.estate.service(self.http, folder, **parts)

    async def test_a_person_approves_what_another_computer_drafted(self):
        await self.computer("host").start(self.ticket)
        mac = self.computer("mac")
        self.assertEqual([self.ticket], [r.ticket_id for r in mac.pending()])
        run = await mac.decide(self.ticket, e.CLERK, True)
        self.assertEqual("recorded", run.status)
        self.assertEqual("recorded", self.computer("other").runs.load(self.ticket).status)
        ticket = (await self.http.get(f"/tickets/{self.ticket}")).json()
        self.assertEqual(("resolved", "b.chen"), (ticket["status"], ticket["approved_by"]))

    async def test_a_ticket_starts_once_across_hosts(self):
        await self.computer("host").start(self.ticket)
        before = dict(self.container.blobs)
        run = await self.computer("second").start(self.ticket)
        self.assertEqual("awaiting_approval", run.status)
        self.assertEqual(before, self.container.blobs)

    async def test_the_agent_drafts_without_writing_files(self):
        """Its identity can only read the share, so a draft must not need more."""
        with patch.object(self.estate.share, "update", side_effect=AssertionError("wrote to the share")):
            run = await self.computer("host").start(self.ticket)
        self.assertEqual("awaiting_approval", run.status)

    def test_a_blob_name_cannot_leave_the_ticket_folder(self):
        self.container.upload_blob("EX-1/../../escaped", b"x")
        with self.assertRaises(ValueError):
            SharedRunStore(self.estate.root / "mac", self.container).load("EX-1")

    async def call(self, body) -> httpx.Response:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(host.app), base_url="http://agent") as http:
            return await http.post("/invocations", content=body if isinstance(body, str) else json.dumps(body))

    async def test_the_endpoint_drafts(self):
        service = self.computer("host")
        with patch.dict(os.environ, {"TICKET_API": "http://tickets"}), patch.object(settings, "parts"), \
                patch.object(settings, "service", return_value=service):
            answer = await self.call({"tickets": [self.ticket, "EX-0"]})
        self.assertEqual(200, answer.status_code)
        drafted, missing = answer.json()["results"]
        self.assertIn(f"{self.ticket}: awaiting_approval short_pay", drafted)
        self.assertTrue(missing.startswith("EX-0: "))

    async def test_the_endpoint_refuses_everything_else(self):
        for body in ({"approve": self.ticket}, {"tickets": [self.ticket], "approved_by": "m.larsen"}, {"tickets": []},
                     {"tickets": "EX-1"}, [], "not json"):
            self.assertEqual(400, (await self.call(body)).status_code, body)

    async def test_checks_name_each_service_that_fails(self):
        with patch.dict(os.environ, clear=True):
            lines, failed = await checks.run()
        by_name = {line.split(":")[0]: line for line in lines}
        self.assertIn("Set TICKET_API first", by_name["ticket API"])
        self.assertEqual("run state: ok", by_name["run state"])  # With nothing set, state is a local folder.
        self.assertEqual(len(checks.CHECKS) - 1, failed)

    def test_settings_name_every_variable_the_agent_needs(self):
        given = set(re.findall(r"^  ([A-Z_]+) +=", (DEPLOY / "settings.ps1").read_text(), re.M))
        self.assertLessEqual({*settings.REQUIRED, "MODEL_PROJECT_ENDPOINT", "WORKFLOW_STATE_URL"}, given)
        self.assertNotIn("FOUNDRY_PROJECT_ENDPOINT", given)  # Foundry sets it, and it is another project's.

    async def test_the_model_can_be_in_another_project_than_the_host(self):
        both = {"FOUNDRY_PROJECT_ENDPOINT": "https://host", "MODEL_PROJECT_ENDPOINT": "https://models", "FOUNDRY_MODEL": "m"}
        with patch.dict(os.environ, both, clear=True), patch("agent_framework.foundry.FoundryChatClient") as client:
            settings.model_client()
        self.assertEqual("https://models", client.call_args.kwargs["project_endpoint"])

    def test_sql_access_is_the_agent_schema_only(self):
        sys.path.insert(0, str(DEPLOY))
        self.addCleanup(sys.path.remove, str(DEPLOY))
        from grant_sql import grant_agent

        ran = []
        cursor = type("Cursor", (), {"execute": lambda self, sql: ran.append(sql)})()
        grant_agent(cursor, "agent-1", "00000000-0000-0000-0000-000000000001")
        self.assertEqual(["GRANT SELECT ON SCHEMA::agent TO [agent-1]"], [s for s in ran if s.startswith("GRANT")])
        with self.assertRaises(ValueError):
            grant_agent(cursor, "x] WITH", "00000000-0000-0000-0000-000000000001")


if __name__ == "__main__":
    unittest.main()
