# Run 3: Run the agent on your Mac with a Foundry model

Give the same exception to the agent. The code runs on your Mac. The model, contract search, invoice reader and Northwind's systems are all in Azure.

This guide is the commands only. [Guide 5](../5-create-an-agent.md) explains each part and how to check it.

Commands are for PowerShell 7 on macOS. You need:

- [Stage 1](1-deploy-azure.md) deployed, and `make reset` run if you worked any tickets by hand
- Azure CLI 2.80 or later (`az version`)
- Owner on the subscription, or the rights to create resources and assign roles

Use one terminal throughout, starting at the root of the repo.

## 1. Set the variables

Run this first, and again whenever you open a new terminal. It makes the new resources' names from the suffix stage 1 generated, so you have nothing to fill in:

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
$PLATFORM = 'rg-agent-platform'
$LOCATION = 'swedencentral'
$SUFFIX = ([uri]$env:FILES_ENDPOINT).Host.Split('.')[0].Substring(4)
$FOUNDRY = "foundry-northwind-$SUFFIX"
$SEARCH = "search-northwind-$SUFFIX"
$env:FOUNDRY_PROJECT_ENDPOINT = "https://$FOUNDRY.services.ai.azure.com/api/projects/northwind-exceptions"
$env:FOUNDRY_MODEL = 'gpt-5.2'
$env:CONTENT_UNDERSTANDING_ENDPOINT = "https://$FOUNDRY.services.ai.azure.com"
$env:SEARCH_ENDPOINT = "https://$SEARCH.search.windows.net"
$env:SEARCH_INDEX = 'contracts'
$env:SEARCH_SEMANTIC_CONFIGURATION = 'clauses'
$env:PEOPLE_FILE = "$HOME/northwind-people.json"

"$env:TICKET_API  $FOUNDRY  $SEARCH"
```

You should see an address and two names that end in the same eight characters. Stay in `build/workflow` for the rest of this guide.

## 2. Create the agent's services

You do steps 2 to 4 once. First, a Foundry resource and project with two models: one for the agent, and an embedding model that the invoice reader needs.

```powershell
az group create --name $PLATFORM --location $LOCATION --output none
az cognitiveservices account create --name $FOUNDRY --resource-group $PLATFORM --location $LOCATION `
  --kind AIServices --sku S0 --custom-domain $FOUNDRY --assign-identity --allow-project-management true --output none
az cognitiveservices account project create --name $FOUNDRY --resource-group $PLATFORM --location $LOCATION `
  --project-name northwind-exceptions --output none
az cognitiveservices account deployment create --name $FOUNDRY --resource-group $PLATFORM `
  --deployment-name gpt-5.2 --model-name gpt-5.2 --model-version 2025-12-11 --model-format OpenAI `
  --sku-name GlobalStandard --sku-capacity 50 --output none
az cognitiveservices account deployment create --name $FOUNDRY --resource-group $PLATFORM `
  --deployment-name text-embedding-3-large --model-name text-embedding-3-large --model-version 1 --model-format OpenAI `
  --sku-name GlobalStandard --sku-capacity 50 --output none
```

Then the search service, with API keys turned off:

```powershell
az search service create --name $SEARCH --resource-group $PLATFORM --location $LOCATION `
  --sku basic --semantic-search free --disable-local-auth true --output none
```

## 3. Give yourself access

The first role is **Foundry User**, by its ID because Azure renamed it recently:

```powershell
$ME = az ad signed-in-user show --query id --output tsv
$FOUNDRY_ID = az cognitiveservices account show --name $FOUNDRY --resource-group $PLATFORM --query id --output tsv
$SEARCH_ID = az search service show --name $SEARCH --resource-group $PLATFORM --query id --output tsv
az role assignment create --role 53ca6127-db72-4b80-b1b0-d745d6d5456d --scope $FOUNDRY_ID `
  --assignee-object-id $ME --assignee-principal-type User --output none
foreach ($role in 'Search Service Contributor', 'Search Index Data Contributor') {
  az role assignment create --role $role --scope $SEARCH_ID `
    --assignee-object-id $ME --assignee-principal-type User --output none
}
```

Wait about 10 minutes for the roles to work. A 401 or 403 in the next step means you need to wait longer.

## 4. Set up the agent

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

## 5. Run one exception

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

## 6. Try the cases it should stop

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

The search service is billed even when idle. This deletes everything from step 2 and can't be undone. The second command frees the Foundry name so you can use it again:

```powershell
az group delete --name $PLATFORM
az cognitiveservices account purge --name $FOUNDRY --resource-group $PLATFORM --location $LOCATION
```

## If something fails

| You see | Do this |
|---------|---------|
| 401 or 403 | Wait for the roles in step 3, up to 10 minutes or so |
| `Set SQL_SERVER... first` | Run step 1 again in this terminal |
| `is already resolved` | Run `make -C ../.. reset` |
| Northwind's systems refuse you | Your IP address changed. Run `make -C ../.. build` |
| A quota error when you create a model | Lower `--sku-capacity`, or request quota in the Foundry portal |
| `429` during a run | Raise `--sku-capacity`: run the `deployment create` command again with a higher number |
| `failed` after a dropped connection | `.venv/bin/python -m exceptions_workflow retry <ticket>` |

Next: [4. Deploy the agent to Azure](4-deploy-the-agent.md)
