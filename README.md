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
| Build the agent: the exception workflow | Built and tested, with three ways to host it; not yet run against Azure; [see its README](build/workflow/README.md) |
| [Guide to building the agent](workshop/5-create-an-agent.md) | Ready; Azure steps not yet run |
| Guides for securing and governing the agent | To come; tasks are in [TASKS.md](TASKS.md) |

## What's in the repo

| Path | Contents |
|------|----------|
| [workshop/run/](workshop/run/) | Commands to deploy Northwind and the agent's services, work the process by hand, run the agent and deploy it |
| [workshop/run/stage2/](workshop/run/stage2/README.md#run-individual-steps) | Run the manual invoice investigation one script at a time |
| [workshop/](workshop/) | The [agenda](workshop/0-agenda.md) and guides, numbered in reading order |
| [workshop/northwind-example/](workshop/northwind-example/northwind-invoice-exceptions.md) | The worked example: findings for Northwind. [Prove it](workshop/northwind-example/proposal/prove-it.md) tests the design on past cases |
| [workshop/review/](workshop/review/) | Material still being sorted |
| [TASKS.md](TASKS.md) | Task list for every module |
| [build/workflow/](build/workflow/README.md) | The invoice exception workflow |
| [build/deploy/](build/deploy/) | Templates and scripts that host the agent on Azure |
| [seed-data/](seed-data/README.md) | Database schema, data generator and loader |
| [mock-ticketing-src/](mock-ticketing-src/README.md) | The ticketing API |
| [bicep-deployments/](bicep-deployments/) | Azure templates and the deployment script |

## Get started

### 1. Run it

Short guides with the exact commands, for PowerShell 7 on macOS. Do them in order:

| Stage | Guide | Status |
|-------|-------|--------|
| 1 | [Deploy the Azure infrastructure](workshop/run/1-deploy-azure.md) | Ready |
| 2 | [Work the process by hand](workshop/run/2-work-it-by-hand.md) | Ready |
| 3 | [Run the agent on your Mac with a Foundry model](workshop/run/3-run-the-agent-locally.md) | Ready; its Azure commands haven't been run yet |
| 4 | [Deploy the agent to Azure](workshop/run/4-deploy-the-agent.md) on Container Apps, in Foundry, or in Foundry on your own AKS cluster | Ready; not run against Azure yet |

To test the code without Azure, run `make test`.

### 2. Learn the method

The [agenda](workshop/0-agenda.md) shows all three parts and what is ready so far.

1. [Learn the process](workshop/1-learn-the-process.md), then [walk through one exception](workshop/1.1-walk-through-one-exception.md)
2. [Break it down](workshop/2-break-it-down.md)
3. [Map steps to technical enablers](workshop/3-map-steps-to-technical-enablers.md)
4. [Choose an agent architecture](workshop/4-choose-an-agent-architecture.md)
5. [Create an agent](workshop/5-create-an-agent.md)

The [cliff notes](workshop/9-cliff-notes.md) are a short summary.

Explore the deployed systems as if you were seeing them for the first time. Leave `seed-data/out/answer_key/` closed, if you have generated it: it holds the right answer for every exception.
