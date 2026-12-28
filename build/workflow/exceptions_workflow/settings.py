"""Connects each part to its Azure service, from environment variables."""

import base64
import json
import os
from dataclasses import dataclass
from pathlib import Path

import httpx

from .azure import AzureContractSearch, AzureShare, ContentUnderstandingReader, create_contract_index, share_reader
from .erp import Erp
from .models import RECOMMENDER, Person, Role
from .service import ExceptionService, RunStore
from .steps import Writers, build
from .writers import Outbox, TicketWriter, Tracker

HERE = Path(__file__).resolve().parents[1]
REQUIRED = ["SQL_SERVER", "SQL_DATABASE", "FILES_ENDPOINT", "TICKET_API", "FOUNDRY_MODEL",
            "SEARCH_ENDPOINT", "SEARCH_INDEX", "CONTENT_UNDERSTANDING_ENDPOINT"]


@dataclass
class Parts:
    erp: object
    share: object
    reader: object
    contracts: object
    client: object


def _env(*names: str) -> list[str]:
    if missing := [n for n in names if not os.environ.get(n)]:
        raise ValueError(f"Set {', '.join(missing)} first. workshop/5-create-an-agent.md shows where each value comes from.")
    return [os.environ[n] for n in names]


def _credential():
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential()


def _model_project() -> str:
    """The variable that names the model's project. Foundry sets the second one itself, to the project hosting the agent."""
    return "MODEL_PROJECT_ENDPOINT" if os.environ.get("MODEL_PROJECT_ENDPOINT") else "FOUNDRY_PROJECT_ENDPOINT"


def model_client():
    from agent_framework.foundry import FoundryChatClient
    from azure.identity.aio import DefaultAzureCredential

    from .agents import STEP_LIMITS

    endpoint, model = _env(_model_project(), "FOUNDRY_MODEL")
    return FoundryChatClient(project_endpoint=endpoint, model=model, credential=DefaultAzureCredential(),
                             function_invocation_configuration=STEP_LIMITS)


def _on(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() == "true"


async def start_tracing(client) -> None:
    """Send this process's traces to the Application Insights resource connected to the model's Foundry project.

    Off unless WORKFLOW_TRACING is true. Prompts, answers and search words are left out unless
    WORKFLOW_TRACE_CONTENT is true as well, because they include contract text.
    """
    if _on("WORKFLOW_TRACING"):
        await client.configure_azure_monitor(enable_sensitive_data=_on("WORKFLOW_TRACE_CONTENT"))


def erp() -> Erp:
    return Erp(*_env("SQL_SERVER", "SQL_DATABASE"), _credential())


def share() -> AzureShare:
    return AzureShare(*_env("FILES_ENDPOINT"), _credential())


def invoice_reader() -> ContentUnderstandingReader:
    return ContentUnderstandingReader(*_env("CONTENT_UNDERSTANDING_ENDPOINT"),
                                      os.environ.get("INVOICE_ANALYZER", "northwindInvoice"), _credential())


def contract_search() -> AzureContractSearch:
    return AzureContractSearch(*_env("SEARCH_ENDPOINT", "SEARCH_INDEX"), _credential(),
                               os.environ.get("SEARCH_SEMANTIC_CONFIGURATION"))


def create_index() -> int:
    endpoint, index, files = _env("SEARCH_ENDPOINT", "SEARCH_INDEX", "FILES_ENDPOINT")
    return create_contract_index(endpoint, index, _credential(), share_reader(files, _credential()))


def ticket_api() -> str:
    return _env("TICKET_API")[0]


def parts() -> Parts:
    _env(*REQUIRED, _model_project())  # Checked together, so one message names everything that is missing.
    return Parts(erp(), share(), invoice_reader(), contract_search(), model_client())


def state_folder() -> Path:
    return Path(os.environ.get("WORKFLOW_STATE") or HERE / "state")


def run_store(state: Path) -> RunStore:
    """Local folders, or a blob container when WORKFLOW_STATE_URL names one."""
    if not (url := os.environ.get("WORKFLOW_STATE_URL")):
        return RunStore(state / "runs")
    from azure.storage.blob import ContainerClient

    from .shared_state import SharedRunStore

    return SharedRunStore(state / "shared-runs", ContainerClient.from_container_url(url, credential=_credential()))


def service(parts: Parts, http: httpx.AsyncClient, state: Path) -> ExceptionService:
    tickets = TicketWriter(http)
    writers = Writers(tickets, Outbox(state / "outbox"), Tracker(parts.share))
    return ExceptionService(tickets, run_store(state), lambda checkpoints: build(
        parts.erp, parts.share, parts.reader, parts.contracts, parts.client, writers, checkpoints))


def person(sign_in: str) -> Person:
    """The approver, looked up in people.json by sign-in name."""
    people = json.loads(Path(os.environ.get("PEOPLE_FILE") or HERE / "people.json").read_text(encoding="utf-8"))
    found = people.get(sign_in.lower())
    if not found or found["name"].lower() == RECOMMENDER:
        raise PermissionError(f"{sign_in} is not in people.json")
    return Person(name=found["name"], role=Role(found["role"]), sign_in=sign_in)


def signed_in_as() -> str:
    """The name in the Azure CLI's Entra sign-in. Nobody can claim another name on the command line."""
    from azure.identity import AzureCliCredential

    # Straight from Entra over TLS and never handled by anyone else, so its claims can be read as they are.
    body = AzureCliCredential().get_token("https://management.azure.com/.default").token.split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    return claims.get("upn") or claims["preferred_username"]
