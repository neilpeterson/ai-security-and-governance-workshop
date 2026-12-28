# Invoice exception workflow

Takes a Northwind exception from ticket to recorded outcome. It is Option D from [guide 4](../../workshop/4-choose-an-agent-architecture.md): one [Agent Framework](https://learn.microsoft.com/agent-framework/workflows/) workflow in a fixed order, with one agent inside it and a person approving before anything is written.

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

## Run it

It runs on your computer and uses Azure for everything else. [Run the agent locally](../../workshop/run/3-run-the-agent-locally.md) has the commands in order. [Guide 5](../../workshop/5-create-an-agent.md) explains each service and shows where every value comes from. At the root of the repo, `make build` deploys Northwind's systems and the agent's services, and installs this workflow. It needs Python 3.11 or later and the [ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server).

| Part | Variables |
|------|-----------|
| ERP | `SQL_SERVER`, `SQL_DATABASE` |
| File share | `FILES_ENDPOINT` |
| Ticket API | `TICKET_API` |
| Model | `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MODEL` |
| Contract search | `SEARCH_ENDPOINT`, `SEARCH_INDEX`, optional `SEARCH_SEMANTIC_CONFIGURATION` |
| Invoice reader | `CONTENT_UNDERSTANDING_ENDPOINT`, optional `INVOICE_ANALYZER` |
| Traces, off by default | `WORKFLOW_TRACING=true` sends them to Application Insights. `WORKFLOW_TRACE_CONTENT=true` adds prompts, answers and search words, which include contract text |

Run `create-index` and `create-analyzer` once each. Then, in this folder:

```bash
.venv/bin/python -m exceptions_workflow check
.venv/bin/python -m exceptions_workflow run --next 5
.venv/bin/python -m exceptions_workflow pending
.venv/bin/python -m exceptions_workflow show <ticket>
.venv/bin/python -m exceptions_workflow approve <ticket>
```

`check` tests the connection to every service. `decline` takes a `--note`, and `retry` continues a run that failed.

- **Sign-in is Entra only**, through `DefaultAzureCredential`. There are no keys.
- **The approver is whoever is signed in with `az login`**, looked up in [people.json](people.json). Set `PEOPLE_FILE` to use your own copy.
- **To start over**, run `make reset` at the root of the repo. It puts Northwind's data back and deletes the drafts.
- If the estate was deployed before this workflow existed, run `make build` again. It adds the vendor email to the `agent.vendors` view and leaves your SQL data alone.

## Score it against the golden set

`python -m golden_set run` puts past cases through the workflow, up to the approval, and scores the invoice reader, the investigator and the resolver separately. It uses the same Azure services, and it can't write to Northwind's systems. `--with rules` gives the baseline with no model and no Azure. [Prove the Northwind design](../../workshop/northwind-example/proposal/prove-it.md) explains the cases, the thresholds and the order to run things in.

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

Drafts and checkpoints are kept in `state/`, one folder per ticket, because the ticket API accepts an outcome only on resolving. Set `WORKFLOW_STATE` to move it, or `WORKFLOW_STATE_URL` to share it through a blob container, so that a hosted agent can draft and you can approve. The folder holds confidential contract text, and the checkpoints are restored with a restricted form of Python's pickle, so only the workflow's identity and its approvers should be able to read or write it.

## Not built yet

- **Email delivery.** Northwind's mock systems have no mail server, so approved emails are saved in `state/outbox/`.
- **Approval in Teams.** Approvals are command line only. `pending` marks drafts older than 24 hours as overdue, but nobody is notified.
- **Starting on a new ticket.** You start each run. [Guide 4](../../workshop/run/4-deploy-the-agent.md) hosts the agent on Azure, but nothing there watches the queue.

## Test

```bash
.venv/bin/python -m unittest discover -t . tests
```

The tests need no Azure and no model. [stand_ins.py](stand_ins.py) replaces each service with a small local version, and the workflow never imports it. Simple rules stand in for the model, so the tests show that the workflow and controls work, not how good a model is.

The tests generate an estate, run the real ticket API over it and compare results with the answer key. They cover all five traps, restarts, retries, and models that invent citations or draft the wrong outcome.
