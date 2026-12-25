# Invoice exception workflow

Takes a Northwind exception from ticket to recorded outcome. It is Option D from [guide 4](../../docs/4-choose-an-agent-architecture.md): one [Agent Framework](https://learn.microsoft.com/agent-framework/workflows/) workflow in a fixed order, with one agent inside it and a person approving before anything is written.

```mermaid
flowchart TD
    T["Trigger (code)<br/>Starts each ticket once"] --> L["load (code)<br/>Fixed SQL on the agent views"]
    T -->|supplier request, such as bank details| M["AP manager's call-back<br/>Never enters the workflow"]
    L --> R["read_invoice (extraction)<br/>Code checks the result"]
    R --> V["check_variance (code)<br/>Variance and approver"]
    V --> I["investigate (agent)<br/>Contract search only"]
    I --> D["resolve (one model call)<br/>Drafts outcome and email"]
    D --> A["approve (person)<br/>The run pauses here"]
    A --> W["record (code)<br/>Ticket, email, tracker"]
    style A stroke:#2878d8,stroke-width:3px
```

Any step that can't go on safely stops the run and leaves a comment asking a person to finish the ticket.

## Try it without Azure

Needs Python 3.11 or later. Generate the data and start the ticket API, as its [README](../../mock-ticketing-src/README.md) describes. Then, in this folder:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```

```bash
.venv/bin/python -m exceptions_workflow run --next 5
.venv/bin/python -m exceptions_workflow pending
.venv/bin/python -m exceptions_workflow show <ticket> --as b.chen@northwindtraders.example
.venv/bin/python -m exceptions_workflow approve <ticket> --as b.chen@northwindtraders.example
```

Use `m.larsen@northwindtraders.example` for a draft that needs the AP manager. `decline` takes a `--note`, and `retry` continues a run that failed.

Approving writes to the ticket database and to the tracker in `seed-data/out`. Run `generate.py` again and delete `state/` to start over.

**With nothing configured, no model runs.** A stand-in follows simple rules that fit the seed data, so its results show that the workflow and controls work, not how good a model is.

## Use Azure

Each part switches to Azure when you set its variables. You can start with the model alone and keep everything else local.

| Part | Variables | Without them |
|------|-----------|--------------|
| Model | `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MODEL` | Offline rules |
| ERP | `SQL_SERVER`, `SQL_DATABASE` | Generated CSV files |
| File share | `FILES_ENDPOINT` | `seed-data/out/ap-share` |
| Invoice reader | `CONTENT_UNDERSTANDING_ENDPOINT`, optional `INVOICE_ANALYZER` | A parser for the seed layout |
| Contract search | `SEARCH_ENDPOINT`, `SEARCH_INDEX`, optional `SEARCH_SEMANTIC_CONFIGURATION` | Keyword search over the local files |
| Ticket API | `TICKET_API` | `http://localhost:8080` |

- Sign-in is Entra only, through `DefaultAzureCredential`. There are no keys.
- Run `create-analyzer` once before using Content Understanding.
- The search index comes from module 2.3. The fields it needs are listed on `AzureContractSearch` in [azure.py](exceptions_workflow/azure.py).
- If the estate was deployed before this workflow existed, run `deploy.sh` again. It adds the vendor email to the `agent.vendors` view and leaves your data alone.
- With SQL or the file share on Azure, `--as` is refused. The approver is whoever is signed in with `az login`, looked up in [people.json](people.json).

## Score it against the golden set

`python -m golden_set run` puts past cases through the workflow, up to the approval, and scores the invoice reader, the investigator and the resolver separately. It uses whichever parts you have switched to Azure, and it can't write to Northwind's systems. [Prove the Northwind design](../../northwind-example/proposal/prove-it.md) explains the cases, the thresholds and the order to run things in.

## Where each control lives

| Control | How it is enforced |
|---------|--------------------|
| Bank-detail changes are never automated | The trigger sends every supplier-email ticket to the AP manager before any model runs. `vendor_bank_accounts` has no view |
| Supplier text is never an instruction | Unexpected text on an invoice goes to the approver and to neither the investigator nor the resolver. They get numbers that code has checked |
| The arithmetic is exact | [variance.py](exceptions_workflow/variance.py) calculates every amount |
| Amendments are always checked | Code fetches them for every case, and rejects findings that miss one naming the item |
| Citations are real | A quote must appear word for word in a document this run retrieved. The agent gets one retry, then a person takes over |
| Contract search respects permissions | Code sets the vendor and the reader's groups. The model chooses only the search words |
| The right person approves | Code picks the role, from the original variance even if an amendment later explains it. The rule is checked on approval, on resume and before writing |
| The recommender can't approve | Drafts are recorded as `exceptions-workflow`, a name no person can use |
| Only the last step writes | `record` is the only step holding anything that writes. Outside the workflow, the trigger marks a ticket in progress and adds comments |
| Email goes to the supplier on record | The address comes from the vendor record when the email is sent |
| Confidential terms stay with managers | V-013 drafts open for managers only, and ticket comments name its contract without quoting it |

## Run state

Drafts and checkpoints are kept in `state/`, one folder per ticket, because the ticket API accepts an outcome only on resolving. Set `WORKFLOW_STATE` to move it. The folder holds confidential contract text, and the checkpoints are restored with a restricted form of Python's pickle, so only the workflow's identity should be able to read or write it.

## Not built yet

- **Email delivery.** Northwind's mock systems have no mail server, so approved emails are saved in `state/outbox/`.
- **Approval in Teams.** Approvals are command line only. `pending` marks drafts older than 24 hours as overdue, but nobody is notified.
- **Hosting.** Nothing deploys the workflow, creates its managed identity or starts it on a new ticket.

## Test

```bash
.venv/bin/python -m unittest discover -t . tests
```

The tests generate an estate, run the real ticket API over it and compare results with the answer key. They cover all five traps, restarts, retries, and models that invent citations or draft the wrong outcome.
