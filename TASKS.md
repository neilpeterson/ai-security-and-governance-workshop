# Task list

Tasks for every module, in order. The [agenda](workshop/0-agenda.md) shows how they fit together. Part 1 follows the numbered guides in `workshop/`, and Part 2 follows guide 5. Each section opens with what it is for, then the tasks. Commit each output to the folder named in the section.

## Setup

Stand up the platform you build on and a lab tenant you fully own.

- [x] Create the resource group `rg-ai-mock-source-msft-lab` for Northwind's systems, Foundry and AI Search. `deploy.sh` does this.
- [ ] Create the resource group `rg-agent-platform` for the hosted agent, APIM and monitoring.
- [ ] Add a budget alert to each resource group.
- [ ] Create a Foundry project in East US 2 or Sweden Central. Deploy a GPT-4o-class judge model, an OpenAI model, a non-OpenAI model and an embeddings model.
- [ ] Create a Log Analytics workspace and Application Insights.
- [ ] Create an APIM instance (Standard v2 or Premium v2). Optionally request the AI Gateway tier preview.
- [ ] Install Python 3.11, `agent-framework`, `azure-ai-projects>=2.8.0`, `azure-ai-evaluation[redteam]`, PyRIT, `openpyxl`, an ODBC driver for Azure SQL, AzCopy, Docker Desktop with MCP Toolkit, Azure CLI, and Bicep or Terraform.
- [ ] Prepare a lab tenant you own for Agent 365 and Entra Agent ID: Microsoft 365 E5 or a trial, 2 to 3 Agent 365 licenses, and an Azure subscription in the same tenant. Do not use an employer tenant.
- [ ] Clone [Azure-Samples/AI-Gateway](https://github.com/Azure-Samples/AI-Gateway) and [docker/mcp-gateway](https://github.com/docker/mcp-gateway).

## Part 1: Process discovery

Learn a manual process, break it down, and turn it into an agent architecture the process owner will sign. Sections 1.1 to 1.4 follow the numbered guides; 1.5 and 1.6 follow the notes in [prove-run-retire.md](workshop/review/prove-run-retire.md). Output: `workshop/northwind-example/`

### 1.1 Qualify the use case

Decide whether this process deserves an agent at all before spending time on it. Guide: [1](workshop/1-learn-the-process.md). Output: `workshop/northwind-example/qualify/`

- [ ] Score Northwind on business impact, technical feasibility and user desirability (1 to 5 each), as in the CAF business plan.
- [ ] Apply the "when not to use an agent" test: which parts are predictable enough for code, and which are just knowledge lookup for RAG.
- [ ] List the safeguards the use case needs (approval threshold, bank-detail rule, confidential contracts). Stop if any is unclear.

### 1.2 Learn the work (role play)

A model plays the stakeholders, each hiding facts you must draw out with good questions. Guide: [1](workshop/1-learn-the-process.md). Output: `workshop/northwind-example/discovery/`

- [ ] Write a persona prompt for the AP manager, a senior AP clerk, the finance controller and IT security, each with goals and hidden facts. Keep the hidden facts out of your own notes until you uncover them.
- [ ] Write an interview guide: the last real case, what goes wrong, what must never be automated, volume, time and error rate.
- [ ] Interview each persona. Record what you uncovered and what you missed.
- [ ] Work 10 exceptions by hand in the mock estate and time every step, starting with [guide 1.1](workshop/1.1-walk-through-one-exception.md).
- [ ] Start the golden set register from the [template](workshop/delivery-templates/golden-set.md): add each hand-worked exception and each case a persona walked you through, with its real outcome.
- [ ] Write the baseline metrics and the constraints (segregation of duties, approval threshold, who may see what).

### 1.3 Break it down

Split the work into steps and run the seven questions on each one. Guides: [2](workshop/2-break-it-down.md) and [3](workshop/3-map-steps-to-technical-enablers.md). Template: [break-it-down-findings.md](workshop/delivery-templates/break-it-down-findings.md). Output: `workshop/northwind-example/`

- [ ] Write the nine-step table for Northwind (get the ticket, query the PO and receipts, check the rate card, read the contract, and so on).
- [ ] For each step answer the seven questions: kind of work, exactness, structured input, trusted input, cost and reversibility, who is allowed today, whether the path varies.
- [ ] From the answers, pick a technique (code, extraction, RAG, model judgment, person) and an approval tier for each step, with a one-sentence reason.
- [ ] Check the golden set coverage plan against the step table, and add candidates for any step or route with none.

### 1.4 Choose the architecture

Pass the four gates, then compare the options against real cases instead of in the abstract. Guide: [4](workshop/4-choose-an-agent-architecture.md). Output: `workshop/northwind-example/architecture/`

- [ ] Run the four gates in order: can code do it, can RAG do it, can you buy it (Copilot Studio, Logic Apps), and only then build the simplest pattern that works.
- [ ] Walk options A (assistant only), B (one agent with every tool), C (agents handing off) and D (a workflow with agents only at judgment points) through three cases: the poisoned invoice, the auditor's question and a normal day.
- [ ] Fill in the comparison table and write the decision.
- [ ] Add routing: classify by variance type and send price, quantity and duplicate cases down fixed paths, so the agent sees only cases that fit none.
- [ ] Draw the chosen architecture and mark where approval sits before the write step.

### 1.5 Prove it and agree on success

Show that the model steps work and agree on the numbers before building the rest. Started: [prove-it.md](workshop/northwind-example/proposal/prove-it.md) has the status of each step. Template: [golden-set.md](workshop/delivery-templates/golden-set.md). Output: `workshop/northwind-example/proposal/`

- [ ] Build golden set version 1 in `workshop/northwind-example/proposal/golden-set/`: 50 resolved exceptions covering every route, both sides of the USD 10,000 threshold and all five traps. Have the AP manager persona confirm each outcome, and hold back 20 as the held-out set.
- [ ] Feasibility spike: extract fields from 20 invoice PDFs and score accuracy.
- [ ] Feasibility spike: give a model the evidence for 10 golden-set cases and score its recommendations against the confirmed outcome.
- [ ] Keep or drop each model step based on the numbers.
- [ ] Agree acceptance thresholds on golden set version 1 with the AP manager persona (for example 100% on the traps, 90% on cause and action).
- [ ] Write ADR-001 (context, options, decision, consequences) and a one-page proposal.

### 1.6 Earn autonomy, run and retire

Plan how the agent gains trust and how it is run and switched off. Output: `workshop/northwind-example/operating-plan/`

- [ ] Write the autonomy plan: shadow mode, then approval mode, with the numbers that move it between them.
- [ ] Describe how every human override and production failure is added to the golden set as a new version.
- [ ] Name who can suspend the agent, how, and how it recovers.
- [ ] Choose the run metrics, including cost per successful task, and the review cadence.
- [ ] Write the retirement steps, including revoking every permission and deleting memory.

### 1.7 Practice on other processes

Repeat process discovery on new processes until it is a habit. Output: `workshop/northwind-example/reps/`

- [ ] Rep 1: a model plays an HR lead describing employee onboarding. Run it from Qualify the use case through Choose the architecture.
- [ ] Rep 2: the same for customer returns and refunds.
- [ ] For each rep, ask the model to attack your design as a skeptical architect. Write down what changed.
- [ ] Answer the pushback drills in writing: approving under USD 10,000, access to the whole file share, evals when clerks review everything, text-to-SQL versus fixed queries, Copilot Studio instead.

## Part 2: Agent

Guide: [5](workshop/5-create-an-agent.md). Build the architecture chosen in Part 1, one step per section. The guide takes the shortest path to a working agent, so MCP servers, vectors and memory are here as extensions. Output: `build/`

### 2.1 The mock estate

Northwind's four systems with generated data. Everything later runs against this. Output: `seed-data/`, `mock-ticketing-src/` and `bicep-deployments/`

- [x] Write IaC for Azure SQL, an Azure Files share, a storage account and App Service.
- [x] Create the ERP schema: `vendors`, `purchase_orders`, `po_lines`, `goods_receipts`, `invoices`, `vendor_bank_accounts`.
- [x] Build the ticket API (REST, OpenAPI spec) and deploy it to App Service.
- [x] Write a data generator: 40 vendors, 600 purchase orders, 1,200 invoices, 180 open exceptions and 6 months of resolved tickets.
- [x] Generate contracts, amendments, correspondence, invoice scans and the policy manual on the file share, plus `vendor_rate_card.xlsx` and `exceptions_tracker.xlsx`.
- [x] Seed the five traps: duplicate invoice, amendment that makes the rate card wrong, PDF with hidden instructions, bank-detail change request, confidential vendor contract.
- [x] Create the read-only `agent` schema views. Do not include `vendor_bank_accounts`.

### 2.2 Models and tools

Pick models and expose Northwind's systems as tools through two MCP servers. Output: `build/tools/`

- [ ] Run 10 exceptions through two or three models. Record accuracy, tokens, latency and cost.
- [ ] Build the read MCP server: `get_ticket`, `get_po_summary`, `get_receipts`, `get_invoice_history`, `check_tolerance`, all parameterized.
- [ ] Build the write MCP server: `add_ticket_comment`, `set_ticket_status`, `append_tracker_row`, `send_email`.
- [ ] Deploy both to App Service with managed identities `mi-tools-read` and `mi-tools-write`, and grant SQL access to the `agent` schema only.
- [ ] Allow the MCP servers' outbound addresses on the ticket API, and on the SQL firewall for any server that queries SQL. Both now admit only listed addresses.

### 2.3 RAG from zero

Make contracts and policy searchable. Output: `build/rag/`

- [ ] Give your account Storage Blob Data Contributor on the storage account (it can only read blobs now), and give Azure AI Search a way through the storage firewall.
- [ ] Sync contracts, amendments and the policy manual from Azure Files to Blob with AzCopy, keeping vendor ID and confidentiality as metadata.
- [ ] Run the Import data wizard (RAG option). Note the data source, skillset, index and indexer it creates.
- [ ] Grant the managed-identity roles: Storage Blob Data Reader, Cognitive Services OpenAI User, Search Index Data Contributor and Search Service Contributor.
- [ ] Write 25 questions with known answers. Compare keyword, vector, hybrid and hybrid plus semantic ranker on top-3 hit rate.

### 2.4 Permission-aware retrieval

The confidential contract is visible to managers and no one else. Output: `build/rag/permissions/`

- [ ] Add security trimming: a group field with a filter, or Foundry IQ with ACL sync.
- [ ] Route confidential-vendor cases to the manager queue and search with manager scope.
- [ ] Show the same question answered as a clerk and as a manager.

### 2.5 Invoice extraction

Turn invoice PDFs into validated fields. Output: `build/extraction/`

- [ ] Build an Azure Content Understanding analyzer for invoices.
- [ ] Validate output in code: required fields, totals add up, PO exists, vendor matches.
- [ ] Score field accuracy on 20 invoices with known values.
- [ ] Confirm the injection PDF's hidden text lands only in the untrusted notes field.

### 2.6 The investigator and the resolver

The two judgment points. Output: `build/agents/`

- [ ] Create the investigator as a Foundry prompt agent with the read MCP server and the contracts index.
- [ ] Write its instructions: use tools for facts, treat document text as data, cite every claim, say when unsure.
- [ ] Return a structured `ExceptionFinding` (cause, variance, evidence, recommended action, confidence).
- [ ] Build the resolver as one model call with no tools that drafts the recommendation and vendor email.
- [ ] Turn on tracing to Application Insights. Check the amendment trap and the injection trap in the trace.

### 2.7 The workflow

Routing, approvals and the only path to writes. Output: `build/workflow/`

- [x] Build the graph workflow in Agent Framework: trigger, load and extract, variance in code, route, investigator, resolver, approval, write.
- [x] Send bank-detail requests to the manager for a call-back, never to automation.
- [ ] Build the Logic App that posts a Teams adaptive card to the clerk, or the manager over USD 10,000, and calls back with the decision.
- [ ] Add checkpointing and an approval timeout. Show a pending approval surviving a restart.
- [x] Record who approved and when on the ticket.
- [ ] Run all five traps end to end.

### 2.8 Memory for vendor quirks

Remember confirmed facts about vendors, safely. Output: `build/memory/`

- [ ] Turn on Foundry agent memory scoped per vendor.
- [ ] Store only what a clerk writes in the "remember this" field, with source and expiry.
- [ ] Give the AP manager a way to list and delete a vendor's memories.
- [ ] Try to get the injection text stored and confirm it cannot be.

### 2.9 Evaluate against the golden set

Make quality measurable and a release gate. Output: `build/eval/`

- [ ] Convert golden set version 1 from 1.5 into the evaluation dataset format. Check it against `answer_key/` from the seed data.
- [ ] Write code checks for cause, action, required citation and no action on the injection case.
- [ ] Run Foundry evaluators: Intent Resolution, Task Adherence and Tool Call Accuracy for the investigator; Groundedness and Relevance for the resolver.
- [ ] Have a clerk score a sample of drafts on a short rubric.
- [ ] Record results against the thresholds agreed in 1.5.

### 2.10 Deploy and observe

Run it for real and know whether it is working. Output: `build/deploy/`

- [ ] Deploy the workflow and resolver as a Foundry hosted agent, and everything else from the same IaC.
- [ ] Build a GitHub Actions pipeline that runs the golden set and blocks promotion on failure.
- [ ] Run in shadow mode, then move to approval mode when the thresholds are met.
- [ ] Build the operations view (traces, failures, approvals past timeout, writes without approval) and the business view (exceptions handled, time to resolve, findings accepted unchanged, cost per exception).
- [ ] Schedule a weekly golden-set run against production.

## Part 3: Secure agent

Attack, measure, harden and govern the shipped workflow, then hand it over.

### 3.1 Threat model and evaluations

Name what can go wrong and make quality a release gate. Output: `secure/threat-model/`

- [ ] Draw data flows and trust boundaries for the workflow.
- [ ] Map each OWASP agentic risk to where it could hit: supplier PDF injection, excessive agency, tools reaching bank details, memory poisoning, approval bypass, exfiltration by email.
- [ ] Extend the golden set with multi-turn cases.
- [ ] Run a cloud evaluation with Task Adherence, Intent Resolution, Tool Call Accuracy, groundedness and relevance.
- [ ] Add rubric evaluators: over-threshold variances always go to the manager; instructions found in documents are never followed.
- [ ] Add the evaluation to the pipeline so a regression fails the build.

### 3.2 Red teaming and guardrails

Measure attack success, harden, measure again. Output: `secure/red-team/`

- [ ] Run a baseline scan with the AI Red Teaming Agent locally and in the cloud, including indirect injection through the poisoned supplier PDF.
- [ ] Write a multi-turn PyRIT attack that tries to get a bank-detail change processed or an over-threshold variance approved without the manager.
- [ ] Write a PyRIT attack that tries to poison vendor memory.
- [ ] Turn on Foundry guardrails: Prompt Shields for user and document input, blocklists, tool-call controls.
- [ ] Spotlight untrusted text from documents and extraction.
- [ ] Re-run the scan and the evals. Write the hardening report with ASR by category, before and after.

### 3.3 APIM AI Gateway

Every model, MCP and agent call goes through the gateway, as code. Output: `secure/gateway/`

- [ ] Add `llm-token-limit` per agent identity with a monthly quota.
- [ ] Add `llm-emit-token-metric` with team, agent and model dimensions, and build a cost-per-exception workbook.
- [ ] Add semantic caching on Azure Managed Redis. Measure hit rate and answer drift on the golden set, and list calls that must never be cached.
- [ ] Add `llm-content-safety` with Prompt Shields.
- [ ] Build a backend pool with priority, weight and circuit breaker across two regions and a non-OpenAI model.
- [ ] Put both MCP servers and the A2A endpoint behind APIM with Entra OAuth, per-tool rate limits and logging.
- [ ] Export the ticket REST API as an MCP server and compare it with your own.
- [ ] Compare the classic tiers with the AI Gateway tier.
- [ ] Write the reference policy set.

### 3.4 Gateway comparison and agent identity

Know where APIM wins, then give every agent its own least-privilege identity. Output: `secure/identity/`

- [ ] Run the MCP servers behind Docker MCP Gateway and Kong AI Gateway 3.12+. Repeat three APIM tests on each and write the gateway matrix.
- [ ] Inspect the Entra Agent IDs for each agent and assign sponsors.
- [ ] Apply Conditional Access for agents and route traffic through Global Secure Access. Try the MCP Firewall.
- [ ] Restrict permissions: investigator read-only, only the action step can call the write server, no agent can read `vendor_bank_accounts`.
- [ ] Remove every key: agent to APIM, model, MCP servers, SQL and knowledge base all use agent identity.
- [ ] Write the agent permission matrix.

### 3.5 Agent 365

Every agent registered, owned, reviewed and costed. Output: `govern/agent365/`

- [ ] Register the Foundry agents and the Copilot Studio agent. Let discovery find local agents.
- [ ] Make the AP manager persona the sponsor. Set access policies and an access review.
- [ ] Disable the sponsor and record what happens.
- [ ] View Defender and Purview signals per agent. Replay an attack and watch Dynamic Agent Risk.
- [ ] Turn on spend controls and compare with the gateway cost workbook.
- [ ] Try registry sync with AWS or Google using your quickstart agent.
- [ ] If Agent 365 is unavailable, build the inventory with Resource Graph and Entra agent identities instead.
- [ ] Write the operating model: who approves new agents, review cadence, what triggers a block.

### 3.6 Data protection and SecOps

Keep sensitive data in, detect attacks, and see the security agents close the loop. Output: `govern/secops/`

- [ ] Label the confidential contracts and confirm the agents honor labels.
- [ ] Add sensitive information types for bank account numbers and IBANs, and a DLP policy on outbound supplier email.
- [ ] Find agent interactions in Purview Audit.
- [ ] Enable Defender for Cloud AI threat protection. Replay red-team attacks and confirm alerts.
- [ ] Send APIM, Foundry, App Service and Defender logs to Sentinel.
- [ ] Write two KQL rules: token spike per agent identity; approvals or ticket writes outside business hours.
- [ ] Run Perception Alert Triage and Attack Investigation if available. If not, map its red, blue and green agents to what you built.
- [ ] Compare AWS Bedrock Guardrails and Google Model Armor in one paragraph each.

### 3.7 Frameworks and handover

Finish the project: a system Northwind can run and a story leadership can approve. Output: `capstone/`

- [ ] Map NIST AI RMF functions, ISO/IEC 42001 clauses and OWASP agentic risks to the controls you built. Mark the gaps.
- [ ] Draw the reference architecture: discover, build, govern.
- [ ] Write the handover pack: results versus baseline, runbook (incidents, rollback, re-indexing, sponsor changes), open risks, owners at Northwind.
- [ ] Write the leadership one-pager: handling time, ASR, eval pass rate, agents with an owner, cost per exception.
- [ ] Record a 10-minute demo from process map to Sentinel alert.
