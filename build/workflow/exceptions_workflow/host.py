"""The agent's endpoint when Foundry hosts it, on Foundry's compute or on your own AKS cluster.

It can check its connections and draft. It can't approve: Foundry doesn't pass on who is calling, so a
name in a request would prove nothing. Approvals come from the command line, signed in with `az login`.

    POST /invocations  {"check": true}
    POST /invocations  {"tickets": ["EX-4568"]}
"""

import logging
import os

import httpx
from azure.ai.agentserver.invocations import InvocationAgentServerHost
from starlette.requests import Request
from starlette.responses import JSONResponse

from . import checks, settings
from .__main__ import start_all

# Without Application Insights, the default setup prints every trace and metric to the log.
connected = os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING")
app = InvocationAgentServerHost(**({} if connected else {"configure_observability": None}))


@app.invoke_handler
async def invoke(request: Request) -> JSONResponse:
    try:
        body = await request.json()
    except ValueError:
        body = None
    if body == {"check": True}:
        return JSONResponse({"results": (await checks.run())[0]})
    tickets = body.get("tickets") if isinstance(body, dict) and len(body) == 1 else None
    if not isinstance(tickets, list) or not tickets or not all(isinstance(t, str) for t in tickets):
        return JSONResponse({"error": 'Send {"check": true} or {"tickets": ["EX-4568"]}.'}, status_code=400)
    async with httpx.AsyncClient(base_url=settings.ticket_api(), timeout=60) as http:
        service = settings.service(settings.parts(), http, settings.state_folder())
        return JSONResponse({"results": (await start_all(service, tickets))[0]})


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app.run()
