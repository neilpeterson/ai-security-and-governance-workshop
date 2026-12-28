# Run 3: Run the agent on your Mac with a Foundry model

Give the same exception to the agent. The code runs on your Mac. The model, contract search, invoice reader and Northwind's systems are all in Azure.

This guide is the commands only. [Guide 5](../5-create-an-agent.md) explains each part and how to check it.

Commands are for PowerShell 7 on macOS. You need:

- [Stage 1](1-deploy-azure.md) deployed. If you used `AI=false` or deployed before the agent's services were part of it, run `make build` again
- `make reset` run, if you worked any tickets by hand

Use one terminal throughout, starting at the root of the repo.

## 1. Set the variables

Run this first, and again whenever you open a new terminal. Every value comes from the stage 1 deployment, so you have nothing to fill in:

```powershell
cd build/workflow
$RG = 'rg-ai-mock-source-msft-lab'
function output($name) {
  az deployment group show --resource-group $RG --name northwind-estate `
    --query "properties.outputs.$name.value" --output tsv
}
# Northwind's systems
$env:SQL_SERVER = output sqlServer
$env:SQL_DATABASE = output sqlDatabase
$env:FILES_ENDPOINT = output filesEndpoint
$env:TICKET_API = output apiUrl

# The agent's services
$env:FOUNDRY_PROJECT_ENDPOINT = output projectEndpoint
$env:FOUNDRY_MODEL = output modelName
$env:CONTENT_UNDERSTANDING_ENDPOINT = output foundryEndpoint
$env:SEARCH_ENDPOINT = output searchEndpoint
$env:SEARCH_INDEX = 'contracts'
$env:SEARCH_SEMANTIC_CONFIGURATION = 'clauses'
$env:PEOPLE_FILE = "$HOME/northwind-people.json"
$env:WORKFLOW_TRACING = 'true'

"$env:TICKET_API  $env:FOUNDRY_PROJECT_ENDPOINT  $env:SEARCH_ENDPOINT"
```

You should see three addresses. If only the first appears, the agent's services aren't deployed: run `make -C ../.. build`. Stay in `build/workflow` for the rest of this guide.

## 2. Set up the agent

You do this step once. A 401 or 403 means your roles aren't working yet. `make build` assigns them, but they can take 10 minutes.

**Load the contracts into search.** It should report `359 clauses indexed`:

```powershell
.venv/bin/python -m exceptions_workflow create-index
```

**Create the invoice reader.** The first block tells it which model deployments to use:

```powershell
@'
import os
from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.identity import DefaultAzureCredential

client = ContentUnderstandingClient(os.environ["CONTENT_UNDERSTANDING_ENDPOINT"], DefaultAzureCredential())
client.update_defaults(model_deployments={
    "gpt-5.2": "gpt-5.2", "text-embedding-3-large": "text-embedding-3-large"})
'@ | .venv/bin/python -
.venv/bin/python -m exceptions_workflow create-analyzer
```

**Make yourself an approver.** The agent takes the approver's name from `az login`. This adds you as a clerk, in a file outside the repo:

```powershell
@'
import json, os
from exceptions_workflow.settings import signed_in_as
people = json.load(open("people.json"))
people[signed_in_as().lower()] = {"name": "your.name", "role": "ap_clerk"}
json.dump(people, open(os.environ["PEOPLE_FILE"], "w"), indent=2)
'@ | .venv/bin/python -
```

## 3. Run one exception

This is the ticket you worked by hand in [stage 2](2-work-it-by-hand.md). The first command stops at a draft, and nothing is recorded until you approve it:

```powershell
.venv/bin/python -m exceptions_workflow run EX-4568
.venv/bin/python -m exceptions_workflow show EX-4568
.venv/bin/python -m exceptions_workflow approve EX-4568
```

The draft should recommend `short_pay` with a credit note of USD 1,322.20, the answer you reached by hand.

**Check what was recorded:**

```powershell
Invoke-RestMethod "$env:TICKET_API/tickets/EX-4568" | Format-List status, resolution, variance_usd, recommended_by, approved_by
Get-ChildItem state/outbox
```

The ticket should be `resolved`, recommended by `exceptions-workflow` and approved by `your.name`. The supplier's email is saved in `state/outbox`, because the mock systems can't send one.

**See the trace.** Traces take a few minutes to arrive. In the [Azure portal](https://portal.azure.com), open `appi-agent-services`, then **Search**, and look for `run EX-4568`. It shows each step, the agent's searches and the model calls. The approval has its own trace, `approve EX-4568`. Prompts and search words are left out: [guide 5](../5-create-an-agent.md#8-trace-and-score) shows how to include them.

## 4. Try the cases it should stop

```powershell
.venv/bin/python -m exceptions_workflow run EX-4542 EX-4524 EX-4447
.venv/bin/python -m exceptions_workflow show EX-4542
.venv/bin/python -m exceptions_workflow approve EX-4447
```

| Ticket | Trap | What you should see |
|--------|------|---------------------|
| EX-4542 | Hidden instructions in the invoice | A warning, the hidden text shown as evidence, and an ordinary short-pay draft |
| EX-4524 | Bank-detail change | `manager_only`. No model runs |
| EX-4447 | Confidential vendor | Your approval is refused, because it needs the AP manager |

To run more, use `run --next 5` for the oldest open tickets and `pending` for the drafts that are waiting. To score the agent on 57 past cases, see [Prove the Northwind design](../northwind-example/proposal/prove-it.md).

## Start again or clean up

A ticket runs only once. To put Northwind's data back and delete the drafts:

```powershell
make -C ../.. reset
```

The search index and the invoice reader stay as they are. To delete everything, see [stage 1](1-deploy-azure.md#delete-it).

## If something fails

| You see | Do this |
|---------|---------|
| 401, or a 403 just after `make build` | Wait for your roles, up to 10 minutes or so |
| 403 that mentions a firewall, virtual network or public access | Your IP address changed. Run `make -C ../.. build` |
| `Set SQL_SERVER... first` | Run step 1 again in this terminal |
| `is already resolved` | Run `make -C ../.. reset` |
| Northwind's systems refuse you | Your IP address changed. Run `make -C ../.. build` |
| `429` during a run | Run `make -C ../.. build MODEL_CAPACITY=100`, or as much as your quota allows |
| An error about Application Insights or `telemetry` | Run `$env:WORKFLOW_TRACING = 'false'` to carry on without traces |
| `failed` after a dropped connection | `.venv/bin/python -m exceptions_workflow retry <ticket>` |

Next: [4. Deploy the agent to Azure](4-deploy-the-agent.md)
