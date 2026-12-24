# FDE Agent Workshop

A hands-on workshop that follows one mock customer engagement, from a manual business process to a secured and governed AI agent on the Microsoft stack. It is written for forward deployed engineers (FDEs): people who learn how a customer works, then build AI systems that do the work with them.

## Scope

The customer is Northwind Traders, a fictional distributor. About 15% of its 1,200 monthly supplier invoices fail to match their purchase order and goods receipt, and clerks resolve each one by hand. You play the FDE who learns that process and designs an agent for it.

| Area | Status |
|------|--------|
| Discover: learn the process, break it down, choose an architecture | Guides ready |
| Mock customer systems on Azure, with generated data | Ready to deploy |
| Build, secure and govern the agent | Guides to come; tasks are in [TASKS.md](TASKS.md) |

## What's in the repo

| Path | Contents |
|------|----------|
| [docs/](docs/) | The [agenda](docs/0-agenda.md) and guides, numbered in reading order |
| [northwind-example/](northwind-example/northwind-invoice-exceptions.md) | The worked example: findings for Northwind, and how to simulate the process [locally](northwind-example/simulate-locally.md) or [on Azure](northwind-example/simulate-on-azure.md) |
| [docs/review/](docs/review/) | Material still being sorted |
| [TASKS.md](TASKS.md) | Task list for every module |
| [seed-data/](seed-data/README.md) | Database schema, data generator and loader |
| [mock-ticketing-src/](mock-ticketing-src/README.md) | The ticketing API |
| [bicep-deployments/](bicep-deployments/) | Azure templates and the deployment script |

## Get started

### 1. Deploy Northwind's systems

You need:

- An Azure subscription where you can create resources and role assignments
- The [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli), signed in with `az login`
- Python 3.11 or later
- The [ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server)

Run this with your public IPv4 address:

```bash
./bicep-deployments/deploy.sh <your-public-ip>
```

It creates the `rg-ai-mock-source-msft-lab` resource group in West US 3, loads the data and prints the ticketing API's address. To use another group or region, add them after the IP.

| Northwind's system | Runs on |
|--------------------|---------|
| Ticketing: 180 open and 420 resolved exceptions | REST API on App Service |
| ERP: vendors, purchase orders, receipts, invoices | Azure SQL |
| File share: contracts, emails, invoices, policy manual, spreadsheets | Azure Files |

Good to know:

- **Access:** only your IP can connect, except that the API can also reach SQL. The API has no sign-in of its own. If your IP changes, run the script again with the new one, then remove the old address from the SQL firewall.
- **Reset the data:** put `SEED_RESET=true` before the command. This also undoes ticket changes.
- **Cost:** App Service and SQL are billed even when idle. Delete the resource group when you finish.

### 2. Work through the guides

The [agenda](docs/0-agenda.md) shows the whole workshop and what is ready so far.

1. [Learn the process](docs/1-learn-the-process.md), then [walk through one exception](docs/1.1-walk-through-one-exception.md)
2. [Break it down](docs/2-break-it-down.md)
3. [Map steps to technical enablers](docs/3-map-steps-to-technical-enablers.md)
4. [Choose an agent architecture](docs/4-choose-an-agent-architecture.md)

The [cliff notes](docs/9-cliff-notes.md) are a short summary.

Explore the deployed systems as you would a new customer's. Leave `seed-data/out/answer_key/` closed, if you have generated it: it holds the right answer for every exception.
