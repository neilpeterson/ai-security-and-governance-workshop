# FDE Agent Workshop: Discover, Build, Secure and Govern

A hands-on, fourteen-day lab workshop that follows one mock customer engagement from a manual business process to a secured, governed AI agent in production. It focuses on the Microsoft stack (Microsoft Foundry, Microsoft Agent Framework, Azure AI Search, Azure API Management AI Gateway, Entra Agent ID, Agent 365, Purview, Defender, Sentinel and Microsoft Perception) and compares non-Microsoft tools where they matter.

The workshop has three parts, in the order a forward deployed engineer (FDE) works:

1. **How to be an FDE**: understand the customer's process and choose an AI architecture that fits it.
2. **How to build agents**: build that architecture with tools, RAG, memory and a human-approved workflow, then ship it.
3. **Agent infrastructure, security and governance**: attack, measure, harden and govern what you shipped, then hand it over.

Because one scenario runs end to end, every security control lands on a design decision you made yourself.

## The scenario: Northwind invoice exceptions

Northwind Traders, a mid-size distributor, receives about 1,200 supplier invoices a month. About 15% fail the three-way match between invoice, purchase order and goods receipt. Four accounts payable (AP) clerks work each exception by hand, at a median of 25 minutes each, across four systems:

| System | What it holds | Mock on Azure |
|--------|---------------|---------------|
| Ticketing system | AP exceptions queue with 6 months of resolved history | Small REST API with an OpenAPI spec on Azure Container Apps |
| Database | ERP tables: vendors, purchase orders, goods receipts, invoices, bank accounts | Azure SQL Database |
| Spreadsheets | Vendor rate card with price tolerances; the manager's exceptions tracker | Excel files on the file share |
| File share | Contracts and amendments, correspondence, invoice scans, AP policy manual | Azure Files |

Variances over USD 10,000 and any change to supplier bank details need AP manager approval. The generated data includes seeded traps (a duplicate invoice, an out-of-date rate card, a supplier PDF carrying hidden instructions, a bank-detail change request and a confidential vendor) that drive the evaluations and the attacks later on.

Target outcomes: median handling time under 8 minutes, at least 80% of exceptions arriving with an investigation and a drafted resolution, at least 95% agreement with human decisions on a golden set, and nothing above the approval threshold happening without a person.

## Who it is for

Cloud and platform architects, security engineers and governance leads who want to work like an FDE: scope an AI use case with a customer, build the agents themselves, and put production-grade guardrails around them. The AI Gateway labs assume you already know APIM policies, products, backends and load balancing.

## How it works

- **14 lab days** in three parts. Each day is about 5 to 6 hours: 1 hour of reading, 4 to 5 hours of lab and 30 minutes writing up.
- **Every day ends in a deliverable** committed to this repo, so by the end the repo is a working reference implementation.
- **Every day ends with a talk track**: the questions the customer, their builders or their security team will ask you.
- **Short on time?** Merge Days 13 and 14, and treat Day 7's low-code and other-cloud pieces as reading.

## End-to-end architecture

By Day 14 Northwind's exception workflow runs on one reference stack in which every agent call is authenticated as an agent, governed at the gateway, filtered by guardrails, logged to SecOps and listed in a registry with an owner. The systems of record sit behind tools that agents reach only through the gateway. It runs in three loops:

| Loop | When | What happens |
|------|------|--------------|
| Request path | Run time | Agents call models and MCP tools only through APIM, using Entra Agent IDs instead of keys. The gateway enforces token quotas, caching, content safety and failover; Foundry guardrails and Purview labels apply at the far end. |
| Assurance | Build time | Evaluations on the golden set and red-team scans run in CI before release. Attack success rate (ASR) is tracked across hardening steps. |
| Governance and SecOps | Always on | Agent 365 and Entra hold the inventory and owners. Gateway logs, Foundry traces and Defender alerts land in Sentinel. Controls are mapped to NIST AI RMF, ISO/IEC 42001 and OWASP. |

## Curriculum

### Part 1: How to be an FDE (Days 1 to 2)

Understand the work before proposing AI, then pick the simplest architecture that hits the targets: determinism where possible, a workflow before an agent, and approval tiers for every action.

| Day | Theme | Deliverable |
|-----|-------|-------------|
| 1 | Discovery and the as-is process | Mock estate as IaC with generated data; process map with time per step; baseline metrics; role-played stakeholder interviews; data and access inventory |
| 2 | Technique selection and architecture decision | Technique map per process step; options matrix (single agent vs workflow vs multi-agent, build vs buy); feasibility spike; approval tiers; golden-set eval plan; ADR and customer proposal |

### Part 2: How to build agents (Days 3 to 7)

Build the chosen architecture in Python with Microsoft Agent Framework and Foundry, from one investigator agent to a checkpointed, human-approved workflow shipped to the AP team.

| Day | Theme | Deliverable |
|-----|-------|-------------|
| 3 | Models, tools and structured data | Investigator agent v0 with parameterized SQL, OpenAPI and rate-card tools, structured output, invoice extraction and tracing |
| 4 | RAG over the file share | Contracts index in Azure AI Search; keyword / vector / hybrid / semantic comparison; cited recommendations |
| 5 | Advanced RAG: Foundry IQ, agentic retrieval and permissions | Permission-aware knowledge base (contracts plus SharePoint policy) and a RAG evaluation report |
| 6 | MCP, memory and the approval workflow | Read and write MCP servers; graph workflow with approval tiers and checkpointing; reviewed vendor memory; A2A |
| 7 | Ship it to the AP team | Hosted agent with CI/CD, event trigger, Teams approvals, business and ops dashboards, pilot readout: the target for Part 3 |

### Part 3: Agent infrastructure, security and governance (Days 8 to 14)

Attack, measure, harden and govern the workflow, then hand it over to the customer.

| Day | Theme | Deliverable |
|-----|-------|-------------|
| 8 | Threat model and evaluations | Threat model mapped to OWASP agentic risks; CI evaluation gate on the golden set |
| 9 | Red teaming and guardrails | ASR before and after hardening, including the poisoned supplier PDF (AI Red Teaming Agent, PyRIT, Prompt Shields) |
| 10 | APIM AI Gateway, advanced | Policy-as-code gateway for model, MCP and A2A traffic: token quotas, semantic caching, content safety, failover, cost per exception |
| 11 | Gateway bake-off and Entra Agent ID | APIM vs Docker MCP Gateway vs Kong comparison; least-privilege agent identities with no shared keys |
| 12 | Agent 365 deep dive | Governed agent inventory with sponsors, access reviews, risk signals and cost controls |
| 13 | Purview, Defender, Sentinel and Microsoft Perception | DLP for bank data; labels honored by agents; Sentinel detections from your own attacks; Perception assessment |
| 14 | Frameworks, capstone and customer handover | Control map (NIST AI RMF, ISO/IEC 42001, OWASP), reference architecture, handover pack with runbook, leadership one-pager and recorded demo |

## Repository layout

Deliverables are organized by phase as the labs are completed:

```
scenario/   Mock Northwind estate: IaC and data generator (Day 1)
fde/        Discovery and architecture decision (day01 to day02)
build/      Agent building labs (day03 to day07)
secure/     Threat model, evals, red teaming, gateway and identity (day08 to day11)
govern/     Agent 365, data protection and SecOps (day12 to day13)
capstone/   Control map, reference architecture, handover pack, one-pager and demo
```

## Prerequisites (Day 0)

Allow half a day before starting:

- An Azure subscription with two resource groups (the mock customer estate and the agent platform), each with a **budget alert**.
- A Foundry project in a region that supports the cloud AI Red Teaming Agent (for example East US 2 or Sweden Central), with a GPT-4o-class judge model plus at least one OpenAI and one non-OpenAI model.
- A Log Analytics workspace and Application Insights, shared by Foundry, APIM, Container Apps and Sentinel.
- An APIM instance (Standard v2 or Premium v2); optionally the AI Gateway tier preview for comparison.
- Local tooling: Python 3.11, `agent-framework`, `azure-ai-projects>=2.8.0`, `azure-ai-evaluation[redteam]`, PyRIT, `openpyxl`, an ODBC driver for Azure SQL, AzCopy, Docker Desktop with MCP Toolkit, Azure CLI, and Bicep or Terraform.
- For Agent 365 and Entra Agent ID labs: a Microsoft 365 tenant you fully control with Agent 365 licenses and an Azure subscription in the same tenant. Day 12 includes a fallback lab if Agent 365 is not available.
- Clones of [Azure-Samples/AI-Gateway](https://github.com/Azure-Samples/AI-Gateway) and [docker/mcp-gateway](https://github.com/docker/mcp-gateway).

## Companion resources

- [calmrocks/ai-engineer-notebooks](https://github.com/calmrocks/ai-engineer-notebooks): about 24 runnable notebooks that build the agent loop, RAG and evals from raw model API calls with no framework. Use them as a warm-up or second pass to see what Agent Framework and Foundry do underneath.

| Workshop day | Notebook sections |
|--------------|-------------------|
| 2: Architecture decision | 06 adaptation, 10 ML system design |
| 3: Models and tools | 01 model APIs |
| 4 to 5: RAG | 03 RAG |
| 6: Agents and MCP | 05 agents |
| 7: Ship it | 08 operations, 09 serving |
| 8: Evaluations | 02 and 04 evals |
| 9: Red teaming | 07 security |
| Optional | 12 capstone |

- Labs and tools: [Azure-Samples/AI-Gateway](https://github.com/Azure-Samples/AI-Gateway), [PyRIT](https://github.com/Azure/PyRIT), [docker/mcp-gateway](https://github.com/docker/mcp-gateway)
- Frameworks: [OWASP GenAI Security Project](https://genai.owasp.org/), [MITRE ATLAS](https://atlas.mitre.org/), [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)

## A note on product status

Many of the products used here are new or in preview (Foundry memory and toolboxes, several agent evaluators, the APIM AI Gateway tier, Entra MCP Firewall, Agent 365 cost controls, the Azure AI Search indexer for Azure Files). Status was last checked in December 2026. Re-check anything marked preview before you start a lab.
