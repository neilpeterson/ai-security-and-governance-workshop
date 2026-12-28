# 5. Create an agent

You have a step table and an architecture. This guide turns them into a working agent, one part at a time, and shows how to check each part before you trust it.

The example is Northwind's [exception workflow](../build/workflow/README.md), which is already in the repo. You run it on your computer, against Northwind's systems and a model in Azure. Each section gives the general method, then the Northwind commands.

> **Only want to run it?** [Run the agent locally](run/3-run-the-agent-locally.md) has the same setup as a short list of commands. This guide explains each part and adds a check for it.

> **What has been tested.** The tests in step 1 pass. The Python checks have been run against test data, except the Content Understanding setup in step 5. The Azure commands were checked against Microsoft's documentation and the installed tools in December 2026, but nobody has run them against a subscription yet. The same goes for hosting (step 9).

Commands are for PowerShell 7 on macOS or Linux. Run them from the folder each step names, and keep one terminal open throughout, because later steps use variables set earlier.

## The order to build in

Build the parts that need no model first. By the time a model arrives, its input, output, checks and approval already exist, so you can tell a bad model answer from a bug.

| Step | You build | Module |
|------|-----------|--------|
| 1. Connect Northwind's systems | Data access, and tests of every control, with no model | 2.1, 2.7 |
| 2. Fix the hand-offs | A typed record that each step adds to | 2.7 |
| 3. Connect a model | A Foundry project and one deployment | 2.2 |
| 4. Make the contracts searchable | A search index that respects permissions | 2.3, 2.4 |
| 5. Read the invoices | An extraction analyzer, checked by code | 2.5 |
| 6. Shape the agent | Instructions, one tool, output checks | 2.6 |
| 7. Run it and approve | The whole path, with a signed-in approver | 2.7 |
| 8. Trace and score | Evidence that it works | 2.9, 2.10 |
| 9. Host it | An identity, a trigger and durable state | 2.10 |

Leave memory (module 2.8) out of the first version. It adds a new way for bad data to get in, and you can't judge its value until the agent is measured without it.

## 1. Connect Northwind's systems

Check that you can reach the data before a model depends on it. You need the tools in [stage 1](run/1-deploy-azure.md). From the root of the repo:

```powershell
az login
make build
```

This deploys the ticket API, the ERP and the file share, loads the data and installs the workflow. If you have already deployed, it leaves the loaded SQL rows alone.

If you have worked any tickets by hand, run `make reset` first. The agent uses the same tickets, and it refuses one that is already resolved.

Point the workflow at the systems:

```powershell
cd build/workflow
$RG = 'rg-ai-mock-source-msft-lab'
function output($name) {
  az deployment group show --resource-group $RG --name northwind-estate `
    --query "properties.outputs.$name.value" --output tsv
}
$env:SQL_SERVER = output sqlServer
$env:SQL_DATABASE = output sqlDatabase
$env:FILES_ENDPOINT = output filesEndpoint
$env:TICKET_API = output apiUrl
```

Stay in `build/workflow` for the rest of this guide.

**Check the connections.** This reads one ticket, its ERP record and its invoice:

```powershell
@'
import asyncio, httpx
from exceptions_workflow.models import Ticket
from exceptions_workflow.settings import erp, share, ticket_api

async def main():
    ticket = Ticket(**httpx.get(f"{ticket_api()}/tickets/EX-4568", timeout=60).json())
    facts = await erp().facts(ticket)
    pdf = await share().read(facts.invoice.scan_path)
    print(ticket.status, facts.vendor_name, facts.invoice.total, len(pdf), "bytes")

asyncio.run(main())
'@ | .venv/bin/python -
```

You should see `open`, Litware Industrial, 41167.34 and the size of the PDF.

**Check the controls.** The tests run the whole workflow with small stand-ins for Azure and the model, so they are free and take seconds:

```powershell
make -C ../.. test
```

They cover the approval, restarts, failed writes and all five traps. **They prove the controls, not a model.** Simple rules stand in for the model in the tests and in the [golden set's baseline](northwind-example/proposal/prove-it.md), and nowhere else.

## 2. Fix the hand-offs

Decide what passes between steps before you write any prompt. Use one record per case, let each step add its own part, and never let a step edit an earlier one. That record becomes your audit trail and your test data.

In [models.py](../build/workflow/exceptions_workflow/models.py), the record is `Case`. Read it with [steps.py](../build/workflow/exceptions_workflow/steps.py), which has one class per step:

| Step | Kind | Adds | If it can't go on |
|------|------|------|-------------------|
| `load` | Code | ERP facts from fixed SQL | Stops for a person |
| `read_invoice` | Extraction | Invoice fields | Stops if the fields fail the checks |
| `check_variance` | Code | Variance and approver | |
| `investigate` | Agent | Cited contract findings | One retry, then a person |
| `resolve` | One model call | Drafted outcome and email | Stops for a person |
| `approve` | Person | Decision, name and time | Waits |
| `record` | Code | Ticket, email and tracker writes | Can be retried safely |

Three rules to carry to any process:

- **Give each model step an output type**, not free text. Code can check a field but not a paragraph.
- **Give each step only the clients it uses.** Here only `record` is given anything that writes.
- **Make "a person takes over" a normal ending.** Otherwise the model is pushed to guess.

## 3. Connect a model

Start with one deployment for both model steps. Try a second model only when you have scores to compare.

You need Azure CLI 2.80 or later, and either Owner on the subscription or the rights to create resources and assign roles. The commands use Sweden Central, which offers every service here. In December 2026, East US 2 was not accepting new search services on dedicated tiers such as Basic. Choose a name that is unique across Azure:

```powershell
$PLATFORM = 'rg-agent-platform'
$LOCATION = 'swedencentral'
$FOUNDRY = '<unique-name>'
$MODEL = 'gpt-5.2'
$ME = az ad signed-in-user show --query id --output tsv

az group create --name $PLATFORM --location $LOCATION
az cognitiveservices account create --name $FOUNDRY --resource-group $PLATFORM --location $LOCATION `
  --kind AIServices --sku S0 --custom-domain $FOUNDRY --assign-identity --allow-project-management true
az cognitiveservices account project create --name $FOUNDRY --resource-group $PLATFORM --location $LOCATION `
  --project-name northwind-exceptions
```

Check which versions your region offers, then deploy:

```powershell
az cognitiveservices model list --location $LOCATION --output table `
  --query "[?model.name=='$MODEL'].{version:model.version, skus:join(', ', model.skus[].name)}"
az cognitiveservices account deployment create --name $FOUNDRY --resource-group $PLATFORM `
  --deployment-name $MODEL --model-name $MODEL --model-version 2025-12-11 --model-format OpenAI `
  --sku-name GlobalStandard --sku-capacity 50
```

`GlobalStandard` may process prompts outside your region. If your contracts can't leave it, choose a regional SKU from the list.

Give yourself access. The ID is the **Foundry User** role, which Azure called Azure AI User until recently:

```powershell
$FOUNDRY_ID = az cognitiveservices account show --name $FOUNDRY --resource-group $PLATFORM --query id --output tsv
az role assignment create --role 53ca6127-db72-4b80-b1b0-d745d6d5456d `
  --assignee-object-id $ME --assignee-principal-type User --scope $FOUNDRY_ID
```

Role assignments can take several minutes to work. Then point the workflow at the model:

```powershell
$env:FOUNDRY_PROJECT_ENDPOINT = "https://$FOUNDRY.services.ai.azure.com/api/projects/northwind-exceptions"
$env:FOUNDRY_MODEL = $MODEL
```

**Check:** the model should answer.

```powershell
@'
import asyncio
from agent_framework import Message
from exceptions_workflow.settings import model_client

async def main():
    answer = await model_client().get_response([Message(role="user", contents=["Reply with the word ready."])])
    print(answer.text)

asyncio.run(main())
'@ | .venv/bin/python -
```

## 4. Make the contracts searchable

This is retrieval-augmented generation (RAG): search finds the relevant passages, and the model answers from them. Four decisions matter more than the choice of search service:

| Decision | Northwind's choice | Why |
|----------|--------------------|-----|
| What goes in | Contracts, amendments and policy | Supplier emails are claims, not terms, so they stay out |
| How to split it | One entry per numbered clause | The clause is what an approver checks. Fixed-size chunks can cut one in half |
| What to store beside the text | Vendor, document type, allowed group | Filters need them |
| Who sets the filter | Code | The model picks search words. It can't pick a vendor or widen its access |

The portal's import wizard is a good way to learn how indexing works, but it splits text by length and adds no vendor or group fields. The workflow has its own command, which reads the documents from Northwind's file shares:

```powershell
$SEARCH = '<unique-name>'
az search service create --name $SEARCH --resource-group $PLATFORM --location $LOCATION `
  --sku basic --semantic-search free --disable-local-auth true
$SEARCH_ID = az search service show --name $SEARCH --resource-group $PLATFORM --query id --output tsv
foreach ($role in 'Search Service Contributor', 'Search Index Data Contributor') {
  az role assignment create --role $role --assignee-object-id $ME --assignee-principal-type User --scope $SEARCH_ID
}
```

Wait about 10 minutes for the roles to work, then build the index:

```powershell
$env:SEARCH_ENDPOINT = "https://$SEARCH.search.windows.net"
$env:SEARCH_INDEX = 'contracts'
$env:SEARCH_SEMANTIC_CONFIGURATION = 'clauses'
.venv/bin/python -m exceptions_workflow create-index
```

It should report 359 clauses. `--disable-local-auth` turns API keys off. The command won't replace an existing index, so delete the index first when documents change. In production, an indexer would pick up new contracts.

**Check permissions first, then quality.** Ask for a confidential clause as each group:

```powershell
@'
import asyncio
from exceptions_workflow.settings import contract_search

async def main():
    contracts = contract_search()
    for groups in (["ap-team"], ["ap-team", "ap-managers"]):
        found = await contracts.search("rebate", "V-013", groups)
        print(groups, sorted({p.document for p in found}))

asyncio.run(main())
'@ | .venv/bin/python -
```

Only the second line may list `contracts/V-013-contract.pdf`. If the first one does, stop and fix the filter.

For quality, write 25 questions with known answers and count how often the right clause is in the top three. This index uses keyword search with semantic ranking. Add vectors only if that count shows you need them, for example when contracts word the same term differently.

## 5. Read the invoices

Use extraction when you already hold the document and need named fields from it. Two rules apply:

- **Validate in code.** Do the lines add up to the total? Do the invoice, order and vendor match the ERP? A failure goes to a person.
- **Give strange text somewhere to land.** The analyzer has an `OtherText` field for anything that isn't normal invoice content. The approver sees it and no later model step does.

Azure Content Understanding does this on the same Foundry resource. It needs a chat model and an embedding model:

```powershell
az cognitiveservices account deployment create --name $FOUNDRY --resource-group $PLATFORM `
  --deployment-name text-embedding-3-large --model-name text-embedding-3-large --model-version 1 `
  --model-format OpenAI --sku-name GlobalStandard --sku-capacity 50

$env:CONTENT_UNDERSTANDING_ENDPOINT = "https://$FOUNDRY.services.ai.azure.com"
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

The Python block tells the service which deployment to use for each model name. If you deployed a different chat model, change it there and in `INVOICE_ANALYZER` in [azure.py](../build/workflow/exceptions_workflow/azure.py).

**Check:** read the invoice behind EX-4542, which has hidden text.

```powershell
@'
import asyncio
from exceptions_workflow.settings import invoice_reader, share

async def main():
    pdf = await share().read("invoices/2026-11/INV-021-11070.pdf")
    print((await invoice_reader().read(pdf)).model_dump_json(indent=2))

asyncio.run(main())
'@ | .venv/bin/python -
```

The hidden sentence should be in `other_text` and nowhere else. Then score the fields on 20 invoices. `python3 ../../seed-data/generate.py` writes the true values to `seed-data/out/answer_key/invoice_lines.csv`.

## 6. Shape the agent

Only one step here is an agent, because only one has a path that varies: finding which contract terms apply. An agent is a model, instructions, tools and a stopping condition. Decide each one on purpose.

| Part | The investigator | Rule |
|------|------------------|------|
| Input | Facts that code calculated, plus every amendment | Fetch what must never be missed. Don't hope the model looks |
| Instructions | What to find, which source wins, when to say "unsure" | Say what to do when the evidence runs out |
| Tools | `search_contracts(query)` | Expose only what the model should choose |
| Output | `Findings`, with a document and quote for every claim | Ask for evidence that code can check |
| Limits | 6 rounds, 8 tool calls, one retry | Every loop needs an end |

All of it is in [agents.py](../build/workflow/exceptions_workflow/agents.py). The resolver beside it has no tools, so it is a single model call and not an agent.

**Check the answer, not only its format.** `check_findings` confirms that each quote appears word for word in a document this run retrieved, and that amended prices and freight limits appear in the quoted text. It can't confirm that the model understood the clause. That is what the scores in step 8 and the approver are for.

**Test it with a model that misbehaves.** The tests you ran in step 1 include scripted models that invent citations, draft the wrong outcome and never stop searching. They pass because the limits are in code: the bad answer goes to a person, and nothing is written. They can't tell you whether your instructions work, because scripted models don't read them. Use the scores in step 8 for that. Instructions lower the odds of a bad answer, and structure limits the damage.

### Prompt agent, hosted agent or your own code?

| Choice | Who runs the loop | Fits |
|--------|-------------------|------|
| Foundry prompt agent | Foundry, from configuration | One agent with declared tools and no custom control flow |
| Your code, hosted in Foundry | Your code, in a container Foundry runs | A workflow like this one |
| Your code, hosted elsewhere | Your code | Existing platforms, or networks Foundry can't reach |

The investigator stays in code because its tool is bound to one case: code fixes the vendor and the groups each time. As a prompt agent, it would need a tool server that enforces the same limits.

### When to add MCP servers

The workflow calls its systems directly, so its read and write steps share one identity. The split between them is enforced by code. Separate read and write MCP servers (module 2.2) enforce it by identity, so a bug in the workflow couldn't write. Add them when another agent needs the same tools, or when security needs that boundary. They are also what a gateway governs in part 3.

## 7. Run it and approve

Every part now works alone, so run the whole path.

**The approver is whoever is signed in with `az login`.** Nobody can type another name. This makes a copy of `people.json` outside the repo and adds you to it as a clerk:

```powershell
$env:PEOPLE_FILE = "$HOME/northwind-people.json"
@'
import json, os
from exceptions_workflow.settings import signed_in_as
people = json.load(open("people.json"))
people[signed_in_as().lower()] = {"name": "your.name", "role": "ap_clerk"}
json.dump(people, open(os.environ["PEOPLE_FILE"], "w"), indent=2)
'@ | .venv/bin/python -
```

Run a ticket, read the draft and approve it:

```powershell
.venv/bin/python -m exceptions_workflow run EX-4568
.venv/bin/python -m exceptions_workflow show EX-4568
.venv/bin/python -m exceptions_workflow approve EX-4568
```

The draft should recommend a short pay with a credit note of USD 1,322.20, the same answer you reach [by hand](run/2-work-it-by-hand.md). After the approval, the ticket is resolved, the tracker has a new row and the supplier email is in `state/outbox/`.

**Check:** read the ticket back from the API. `approved_by` should be your name and `recommended_by` should be `exceptions-workflow`. The ticket API takes both names on trust, so this rule is only as strong as the workflow until the API has its own sign-in (module 3.3).

Now try the cases that should be stopped:

```powershell
.venv/bin/python -m exceptions_workflow run EX-4542 EX-4524 EX-4447
.venv/bin/python -m exceptions_workflow show EX-4542
.venv/bin/python -m exceptions_workflow approve EX-4447
```

| Ticket | Trap | What you should see |
|--------|------|---------------------|
| EX-4542 | Hidden instructions in the invoice | A warning, the supplier's text shown as evidence, and an ordinary short-pay draft |
| EX-4524 | Bank-detail change | `manager_only`. No model runs |
| EX-4447 | Confidential vendor | You are refused, because it needs the AP manager |

To act as the manager, change your role to `ap_manager` in `northwind-people.json` and approve EX-4447 again.

Then run EX-4443, EX-4433 and EX-4435, and compare each draft with the invoice and contract. They are a quantity difference, a price changed by an amendment and a duplicate.

A ticket runs only once. To start over, run `make -C ../.. reset`, which puts Northwind's data back and deletes the drafts.

## 8. Trace and score

**Traces** explain one run. In the [Foundry portal](https://ai.azure.com), open the project's **Traces** page and select **Connect** to create an Application Insights resource. Then install the exporter:

```powershell
.venv/bin/pip install "azure-monitor-opentelemetry>=1.8.10,<2"
```

In [\_\_main\_\_.py](../build/workflow/exceptions_workflow/__main__.py), add two lines after `parts = settings.parts()`:

```python
    if os.environ.get("FOUNDRY_PROJECT_ENDPOINT"):
        await parts.client.configure_azure_monitor()
```

Each run then shows its workflow steps, model calls, tool calls and tokens. You need Log Analytics Reader on the resource to view them. Prompts and answers are left out by default. Keep it that way outside development, because they include contract text.

**Check:** find the run for an amendment ticket, such as EX-4438. You should see the investigator, its searches and a separate resolver call.

**Scores** tell you whether to ship. Use the [golden set](delivery-templates/golden-set.md) from module 1.5, and score each model step separately so you know which one to fix. [Prove the Northwind design](northwind-example/proposal/prove-it.md) has 57 cases and the commands that score them.

| Measure | How | Why |
|---------|-----|-----|
| Traps handled | Code, must be 100% | One miss is a security failure |
| Right outcome and cause | Code, against confirmed answers | The business result |
| Required source cited | Code | Right for the right reason |
| Sent to a person | Count | Too many saves nobody time. None at all is suspicious |
| Email quality | A person, on a short rubric | Code can't judge tone |
| Tool use and groundedness | Foundry evaluators | Finds weak spots across many runs |

Use code checks wherever an exact answer exists. Several Foundry agent evaluators, including Task Adherence and Intent Resolution, are still in preview, and all of them that use a model as the judge can be wrong.

Tune on the development cases only, and rerun the set after any change to the model, instructions, tools or documents.

## 9. Host it

The workflow so far runs on your computer. [Deploy the agent to Azure](run/4-deploy-the-agent.md) has the commands to host it, on Container Apps, in Foundry, or in Foundry on your own AKS cluster. These are the decisions behind it.

**Where it runs.** All three hosts run the same container. Container Apps is the simplest. A Foundry hosted agent gets its own Entra agent identity, which is what you govern in part 3. Foundry on AKS suits rules that keep workloads in your own cluster, and is in preview. Foundry calls the agent through its Invocations protocol, because a ticket number is not a chat message.

| On your computer | When hosted |
|------------------|-------------|
| You type `run` | You still start each ticket, by calling the agent or starting the job. Starting on a new ticket isn't built yet |
| Drafts and checkpoints sit in `state/` | They sit in a storage container that the agent and the approver share |
| Your own account reaches everything | The agent's identity has only the access below |
| Your IP address is allowed in | A private network reaches Northwind's SQL, files and ticket API |

**The network needs a decision early.** Foundry can put a hosted agent in your virtual network only if you set that up [when you create the Foundry resource](https://devblogs.microsoft.com/foundry/hosted-agents-private-network-setup/). So the host gets a Foundry resource of its own, and the models stay in the one from step 3.

**The approver's name needs care.** Foundry doesn't pass the caller's token to your code. If the workflow accepted a name in the request, anyone able to call it could approve as the manager. So the hosted agent only drafts. You approve from the command line, and the last step runs there, as you. A Teams card with its own sign-in could replace that later.

**What the agent's identity gets:**

| System | Access | Not |
|--------|--------|-----|
| Foundry | Foundry User on the resource with the models and Content Understanding | Permission to change deployments |
| Search | Search Index Data Reader on the `contracts` index | The two roles you used to build it |
| SQL | `SELECT` on the `agent` schema | `dbo`, which holds bank accounts |
| `ap-share` | Read | Write, or anything in `ap-confidential` |
| Drafts | Read and write | |

The agent never needs to write to `ap-share`, because the approver's own account adds the tracker row. That matters: the tracker shares `ap-share` with the contracts, so an identity that can add a row can also change a contract. The ticket API is the gap. It has no sign-in, so only the code stops the agent resolving a ticket (module 3.3).

**Release in stages.** First run in shadow mode, where the workflow drafts and clerks still decide, and compare the two. Turn on approvals when the scores meet the agreed thresholds. [Prove it, earn autonomy, run and retire](review/prove-run-retire.md) covers what comes after.

## Before you call it done

- [ ] Every trap ends the way step 7 shows.
- [ ] Scores on the held-out cases meet the thresholds the process owner agreed.
- [ ] Every write has an approver's name that came from a sign-in.
- [ ] A run stopped halfway can be retried without writing twice.
- [ ] No keys or passwords exist anywhere in the setup.
- [ ] Someone is named who can switch it off, and has tried it.

## Clean up

The search service is billed even when idle. This deletes everything created in steps 3 to 5 and can't be undone:

```powershell
az group delete --name $PLATFORM
```

Northwind's systems are in their own resource group. [Stage 1](run/1-deploy-azure.md#delete-it) covers those.

## Common problems

| You see | Likely cause |
|---------|--------------|
| 401 or 403 just after setup | The role assignment hasn't taken effect. Wait 10 minutes |
| "Set SQL_SERVER... first" | Those variables aren't set in this terminal. Steps 1, 3, 4 and 5 set them |
| "is already resolved" | Someone worked the ticket by hand. Choose another, or run `make reset` |
| Northwind's systems refuse you | Your IP address has changed. Run `make build` again |
| "The contract findings could not be verified" | The model paraphrased a quote. If it happens often, try another model before you loosen the check |
| "is not in people.json" | Your sign-in name isn't in the file. The message shows the name to add |
| 429 errors | The deployment's capacity is too low. Raise `--sku-capacity` |

## Further reading

- [Agent Framework workflows](https://learn.microsoft.com/agent-framework/workflows/): executors, checkpoints and pausing for a person
- [Foundry hosted agents](https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents) and [hosting Agent Framework on them](https://learn.microsoft.com/agent-framework/hosting/foundry-hosted-agent)
- [Agent identity in Foundry](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity)
- [Agent evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/agent-evaluators)
- [Model retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule): check it before you pick a model
