"""One small read from each service, to show which connection fails on a new host. Changes nothing."""

import asyncio

import httpx
from agent_framework import Message

from . import settings


async def _ticket_api() -> None:
    async with httpx.AsyncClient(base_url=settings.ticket_api(), timeout=30) as http:
        (await http.get("/tickets", params={"limit": 1})).raise_for_status()


async def _search() -> None:
    if not await settings.contract_search().search("price tolerance", "V-003", ["ap-team"]):
        raise LookupError("the index returned nothing")


async def _model() -> None:
    await settings.model_client().get_response([Message(role="user", contents=["Reply with the word ready."])])


async def _state() -> None:
    await asyncio.to_thread(settings.run_store(settings.state_folder()).all)


CHECKS = {
    "ticket API": _ticket_api,
    "ERP database": lambda: settings.erp().vendor_email("V-003"),
    "file share": lambda: settings.share().read("document_manifest.csv"),
    "contract search": _search,
    "invoice reader": lambda: asyncio.to_thread(settings.invoice_reader().check),
    "model": _model,
    "run state": _state,
}


async def _one(name: str, check) -> tuple[str, bool]:
    try:
        await asyncio.wait_for(check(), 90)
        return f"{name}: ok", True
    except Exception as error:  # Every failure is reported, whatever it is.
        return f"{name}: FAILED {type(error).__name__}: {error}"[:300].replace("\n", " "), False


async def run() -> tuple[list[str], int]:
    """A line for each service, and how many failed."""
    results = await asyncio.gather(*(_one(name, check) for name, check in CHECKS.items()))
    return [line for line, _ in results], sum(not passed for _, passed in results)
