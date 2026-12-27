# From Manual Process to Secure Agent

Notes and a working simulation of taking one manual business process through three stages, on the Microsoft stack:

1. **Process discovery:** learn how the work is done today, break it down and choose an architecture.
2. **Agent:** build the agent that does the work with people.
3. **Secure agent:** attack it, harden it and govern it.

## Scope

The process belongs to Northwind Traders, a fictional distributor. About 15% of its 1,200 monthly supplier invoices fail to match their purchase order and goods receipt, and clerks resolve each one by hand. These notes learn that process, then design an agent for it.

| Area | Status |
|------|--------|
| Process discovery: learn the process, break it down, choose an architecture | Guides ready |
| Mock customer systems on Azure, with generated data | Ready to deploy |
| Build the agent: the exception workflow | Built and tested, not yet run against Azure; [see its README](build/workflow/README.md) |
| [Guide to building the agent](docs/5-create-an-agent.md) | Ready; Azure steps not yet run |
| Guides for securing and governing the agent | To come; tasks are in [TASKS.md](TASKS.md) |

## What's in the repo

| Path | Contents |
|------|----------|
| [docs/](docs/) | The [agenda](docs/0-agenda.md) and guides, numbered in reading order |
| [northwind-example/](northwind-example/northwind-invoice-exceptions.md) | The worked example: findings for Northwind, and how to [simulate the process by hand](northwind-example/simulate-on-azure.md). [Prove it](northwind-example/proposal/prove-it.md) tests the design on past cases |
| [docs/review/](docs/review/) | Material still being sorted |
| [TASKS.md](TASKS.md) | Task list for every module |
| [build/workflow/](build/workflow/README.md) | The invoice exception workflow |
| [seed-data/](seed-data/README.md) | Database schema, data generator and loader |
| [mock-ticketing-src/](mock-ticketing-src/README.md) | The ticketing API |
| [bicep-deployments/](bicep-deployments/) | Azure templates and the deployment script |

## Get started

### 1. Deploy Northwind's systems

Everything runs against these systems in Azure. You need:

- An Azure subscription where you can create resources and role assignments
- The [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli), signed in with `az login`
- Python 3.11 or later
- The [ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server)

From the root of the repo:

```bash
make build
```

It finds your public IPv4 address, creates the `rg-ai-mock-source-msft-lab` resource group in West US 3, loads the data and prints the ticketing API's address. It also installs the workflow. To use another group or region, add `RG=<name>` or `LOCATION=<region>`, and use the same values with `make reset`. Without `make`, run `./bicep-deployments/deploy.sh <your-public-ip>`.

| Northwind's system | Runs on |
|--------------------|---------|
| Ticketing: 180 open and 420 resolved exceptions | REST API on App Service |
| ERP: vendors, purchase orders, receipts, invoices | Azure SQL |
| File share: contracts, emails, invoices, policy manual, spreadsheets | Azure Files |

Good to know:

- **Access:** only your IP can connect, except that the API can also reach SQL. The API has no sign-in of its own. If your IP changes, run `make build` again, then remove the old address from the SQL firewall. It uploads the file share again too, so rows added to the tracker spreadsheet are lost.
- **Reset the data:** run `make reset`. It undoes every ticket change and deletes the workflow's drafts.
- **Test the code:** run `make test`. It needs no Azure.
- **Cost:** App Service and SQL are billed even when idle. Delete the resource group when you finish.

### 2. Work through the guides

The [agenda](docs/0-agenda.md) shows all three stages and what is ready so far.

1. [Learn the process](docs/1-learn-the-process.md), then [walk through one exception](docs/1.1-walk-through-one-exception.md)
2. [Break it down](docs/2-break-it-down.md)
3. [Map steps to technical enablers](docs/3-map-steps-to-technical-enablers.md)
4. [Choose an agent architecture](docs/4-choose-an-agent-architecture.md)
5. [Create an agent](docs/5-create-an-agent.md)

The [cliff notes](docs/9-cliff-notes.md) are a short summary.

Explore the deployed systems as if you were seeing them for the first time. Leave `seed-data/out/answer_key/` closed, if you have generated it: it holds the right answer for every exception.
