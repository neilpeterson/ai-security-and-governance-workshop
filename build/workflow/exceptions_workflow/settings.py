"""Chooses each part from the environment: the Azure service if it is configured, otherwise a local stand-in."""

import base64
import json
import os
from dataclasses import dataclass
from pathlib import Path

import httpx

from .documents import LocalContractSearch, LocalShare, TextInvoiceReader
from .erp import AzureErp, LocalErp
from .models import RECOMMENDER, Person, Role
from .service import ExceptionService, RunStore
from .steps import Writers, build
from .writers import Outbox, TicketWriter, Tracker

HERE = Path(__file__).resolve().parents[1]


@dataclass
class Parts:
    erp: object
    share: object
    reader: object
    contracts: object
    client: object

    def describe(self) -> str:
        return ", ".join(f"{name}: {type(part).__name__}" for name, part in vars(self).items())


def _credential():
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential()


def data_folder() -> Path:
    return Path(os.environ.get("NORTHWIND_DATA") or HERE.parents[1] / "seed-data" / "out")


def content_understanding():
    from .azure import ContentUnderstandingReader

    return ContentUnderstandingReader(os.environ["CONTENT_UNDERSTANDING_ENDPOINT"],
                                      os.environ.get("INVOICE_ANALYZER", "northwindInvoice"), _credential())


def create_index() -> int:
    from .azure import create_contract_index

    return create_contract_index(os.environ["SEARCH_ENDPOINT"], os.environ["SEARCH_INDEX"], _credential(), data_folder())


def model_client():
    from .agents import STEP_LIMITS

    if os.environ.get("FOUNDRY_PROJECT_ENDPOINT"):
        from agent_framework.foundry import FoundryChatClient
        from azure.identity.aio import DefaultAzureCredential

        return FoundryChatClient(project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], model=os.environ["FOUNDRY_MODEL"],
                                 credential=DefaultAzureCredential(), function_invocation_configuration=STEP_LIMITS)
    from .offline import OfflineClient

    return OfflineClient(function_invocation_configuration=STEP_LIMITS)


def parts() -> Parts:
    env, data = os.environ, data_folder()
    if env.get("SQL_SERVER"):
        erp = AzureErp(env["SQL_SERVER"], env["SQL_DATABASE"], _credential())
    else:
        erp = LocalErp(data / "erp.db")
    if env.get("FILES_ENDPOINT"):
        from .azure import AzureShare

        share = AzureShare(env["FILES_ENDPOINT"], _credential())
    else:
        share = LocalShare(data / "ap-share")
    reader = content_understanding() if env.get("CONTENT_UNDERSTANDING_ENDPOINT") else TextInvoiceReader()
    if env.get("SEARCH_ENDPOINT"):
        from .azure import AzureContractSearch

        contracts = AzureContractSearch(env["SEARCH_ENDPOINT"], env["SEARCH_INDEX"], _credential(),
                                        env.get("SEARCH_SEMANTIC_CONFIGURATION"))
    else:
        contracts = LocalContractSearch(data)
    return Parts(erp, share, reader, contracts, model_client())


def state_folder() -> Path:
    return Path(os.environ.get("WORKFLOW_STATE") or HERE / "state")


def service(parts: Parts, http: httpx.AsyncClient, state: Path) -> ExceptionService:
    tickets = TicketWriter(http)
    writers = Writers(tickets, Outbox(state / "outbox"), Tracker(parts.share))
    return ExceptionService(tickets, RunStore(state / "runs"), lambda checkpoints: build(
        parts.erp, parts.share, parts.reader, parts.contracts, parts.client, writers, checkpoints))


def person(claimed: str | None) -> Person:
    """The approver, looked up in people.json by sign-in name.

    Against Azure the name comes from the Azure CLI's Entra sign-in and `--as` is refused. With local
    data there is no sign-in to check, so `--as` is taken on trust.
    """
    people = json.loads(Path(os.environ.get("PEOPLE_FILE") or HERE / "people.json").read_text(encoding="utf-8"))
    if os.environ.get("SQL_SERVER") or os.environ.get("FILES_ENDPOINT"):
        if claimed:
            raise PermissionError("--as is for local data only; sign in with az login")
        sign_in = _signed_in_as()
    elif claimed:
        sign_in = claimed
    else:
        raise PermissionError("say who you are with --as")
    found = people.get(sign_in.lower())
    if not found or found["name"].lower() == RECOMMENDER:
        raise PermissionError(f"{sign_in} is not in people.json")
    return Person(name=found["name"], role=Role(found["role"]), sign_in=sign_in)


def _signed_in_as() -> str:
    from azure.identity import AzureCliCredential

    # Straight from Entra over TLS and never handled by anyone else, so its claims can be read as they are.
    body = AzureCliCredential().get_token("https://management.azure.com/.default").token.split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    return claims.get("upn") or claims["preferred_username"]
