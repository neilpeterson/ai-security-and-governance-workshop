"""Tracing: off by default, contract text left out unless asked for, and one trace for each ticket."""

import os
import unittest
from unittest.mock import AsyncMock, patch

from agent_framework.observability import enable_instrumentation
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from . import estate as e
from exceptions_workflow import settings
from exceptions_workflow.__main__ import start_all

SPANS = InMemorySpanExporter()


def setUpModule():
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(SPANS))
    trace.set_tracer_provider(provider)


class SettingTests(unittest.IsolatedAsyncioTestCase):
    async def started(self, **variables):
        client = AsyncMock()
        with patch.dict(os.environ, variables, clear=True):
            await settings.start_tracing(client)
        return client.configure_azure_monitor

    async def test_tracing_is_off_unless_asked_for(self):
        for variables in ({}, {"WORKFLOW_TRACING": "false"}, {"WORKFLOW_TRACE_CONTENT": "true"}):
            (await self.started(**variables)).assert_not_awaited()

    async def test_content_has_its_own_setting(self):
        (await self.started(WORKFLOW_TRACING="true")).assert_awaited_once_with(enable_sensitive_data=False)
        both = await self.started(WORKFLOW_TRACING="true", WORKFLOW_TRACE_CONTENT="true")
        both.assert_awaited_once_with(enable_sensitive_data=True)


class TraceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.estate = e.Estate()
        self.addCleanup(self.estate.close)
        self.addCleanup(enable_instrumentation, enable_sensitive_data=False)
        self.http = self.estate.http()
        SPANS.clear()

    async def asyncTearDown(self):
        await self.http.aclose()

    async def run_ticket(self, kind: str, content: bool):
        enable_instrumentation(enable_sensitive_data=content)
        ticket = self.estate.first(kind)["ticket_id"]
        lines, failed = await start_all(self.estate.service(self.http, self.estate.root / "state"), [ticket])
        self.assertEqual(0, failed, lines)
        return ticket, SPANS.get_finished_spans()

    async def test_a_ticket_is_one_trace_with_the_steps_and_the_search(self):
        ticket, spans = await self.run_ticket("price", content=False)
        run = next(s for s in spans if s.name == f"run {ticket}")
        # The ticket API runs in this process too, and records traces of its own.
        names = [s.name for s in spans if s.context.trace_id == run.context.trace_id]
        for expected in ("executor.process load", "invoke_agent investigator", "execute_tool search_contracts",
                         "invoke_agent resolver", "executor.process approve"):
            self.assertIn(expected, names)

    async def test_contract_text_and_search_words_need_the_second_setting(self):
        for content in (False, True):
            SPANS.clear()
            _, spans = await self.run_ticket("price" if content else "quantity", content)
            recorded = " ".join(s.to_json() for s in spans)
            self.assertEqual(content, "price tolerance" in recorded or "quantity tolerance" in recorded)
            self.assertEqual(content, "You find the contract terms" in recorded)


if __name__ == "__main__":
    unittest.main()
