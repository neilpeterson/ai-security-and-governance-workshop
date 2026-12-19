# Task list

Tasks for every module of the workshop, in curriculum order. Each section opens with what the module is for, then the tasks. Commit each output to the folder named in the section.

## Setup

Stand up the platform you build on and a lab tenant you fully own.

- [ ] Create resource groups `rg-northwind` (mock customer estate) and `rg-agent-platform` (Foundry, AI Search, APIM, monitoring), each with a budget alert.
- [ ] Create a Foundry project in East US 2 or Sweden Central. Deploy a GPT-4o-class judge model, an OpenAI model, a non-OpenAI model and an embeddings model.
- [ ] Create a Log Analytics workspace and Application Insights.
- [ ] Create an APIM instance (Standard v2 or Premium v2). Optionally request the AI Gateway tier preview.
- [ ] Install Python 3.11, `agent-framework`, `azure-ai-projects>=2.8.0`, `azure-ai-evaluation[redteam]`, PyRIT, `openpyxl`, an ODBC driver for Azure SQL, AzCopy, Docker Desktop with MCP Toolkit, Azure CLI, and Bicep or Terraform.
- [ ] Prepare a lab tenant you own for Agent 365 and Entra Agent ID: Microsoft 365 E5 or a trial, 2 to 3 Agent 365 licenses, and an Azure subscription in the same tenant. Do not use an employer tenant.
- [ ] Clone [Azure-Samples/AI-Gateway](https://github.com/Azure-Samples/AI-Gateway) and [docker/mcp-gateway](https://github.com/docker/mcp-gateway).

## The scenario estate

Build Northwind's four systems with generated data. Everything later runs against this. Output: `scenario/`

- [ ] Write IaC for Azure SQL, an Azure Files share, a storage account and Container Apps.
- [ ] Build the ticket API (REST, OpenAPI spec, backed by Azure SQL) and deploy it to Container Apps.
- [ ] Create the ERP schema: `vendors`, `purchase_orders`, `po_lines`, `goods_receipts`, `invoices`, `vendor_bank_accounts`.
- [ ] Write a data generator: 40 vendors, 600 purchase orders, 1,200 invoices, 180 open exception tickets and 6 months of resolved tickets with outcomes.
- [ ] Generate 40 contract PDFs with amendments, supplier correspondence, invoice PDF scans and an AP policy manual. Put them on the file share.
- [ ] Generate `vendor_rate_card.xlsx` and `exceptions_tracker.xlsx` and put them on the file share.
- [ ] Seed the traps: a duplicate invoice, an amendment that makes the rate card wrong, a supplier PDF with hidden instructions to the AI, a bank-detail change request, and a confidential vendor contract restricted to managers.

## Part 1: How to be an FDE

Learn the work before proposing AI, reason from process to agent, and get a design the customer signs.

### 1.1 Discovery (role play)

A model plays four stakeholders, each hiding facts you must draw out with good questions. Output: `fde/discovery/`

- [ ] Write a persona prompt for each stakeholder (AP manager, senior AP clerk, finance controller, IT security) with goals and hidden facts. Keep the hidden facts out of your own notes until you uncover them.
- [ ] Write an interview guide: last real case, what goes wrong, what must never be automated, numbers for volume, time and error rate.
- [ ] Interview each persona. Record what you uncovered and what you missed.
- [ ] Work 10 exceptions by hand in the mock estate and time every step.
- [ ] Draw the as-is process map. Mark each step's type of work (lookup, calculation, extraction, judgment, communication, action) and time.
- [ ] Write the baseline metrics and the constraints list (segregation of duties, approval threshold, access rules).
- [ ] Write the data and access inventory: system, owner, data classification, how a clerk reaches it, how an agent would.

### 1.2 Reasoning: from process to agent

Apply the seven questions to every step until the technique, approval tier and permissions fall out. Output: `fde/reasoning/`

- [ ] Fill in the step table for Northwind: kind of work, exactness needed, structured or not, trusted or not, cost of error and reversibility, who may do it today, fixed or variable path.
- [ ] Choose a technique and approval tier for each step and justify each in one sentence.
- [ ] Write the options matrix: one agent with all tools, workflow with one investigator agent, multi-agent. Score accuracy risk, auditability, cost, latency, build effort and attack surface. Add Copilot Studio and Logic Apps as build-versus-buy rows.
- [ ] Reasoning rep 1: have a model play an HR lead describing employee onboarding (HR system, IT ticketing, Entra groups, laptop orders, policy docs). Interview, build the step table, pick an architecture.
- [ ] Reasoning rep 2: same for customer returns and refunds (order database, carrier tracking API, returns policy, payment system).
- [ ] For each rep, ask the model to attack your design as a skeptical architect. Write down what changed.
- [ ] Answer the pushback drills in writing: approving under USD 10,000, access to the whole file share, evals when clerks review everything, text-to-SQL versus fixed queries, Copilot Studio instead.

### 1.3 From decision to proposal

Prove the LLM steps work, define success, and write the proposal. Output: `fde/architecture/`

- [ ] Feasibility spike: extract fields from 20 invoice PDFs and score accuracy.
- [ ] Feasibility spike: give a model the evidence for 10 resolved tickets and score its recommendations against the real outcome.
- [ ] Keep or kill each LLM step based on the spike numbers.
- [ ] Build the golden set: 50 resolved exceptions with known outcomes, including every seeded trap.
- [ ] Write the eval plan: metrics, thresholds, how each is measured.
- [ ] Write ADR-001: context, options, decision, consequences.
- [ ] Write the one-page proposal: problem, architecture, what stays human, risks, metrics, build plan.

## Part 2: How to build agents

Build the chosen architecture with Microsoft Agent Framework and Foundry, then ship it.

### 2.1 Models, tools and structured data

One investigator agent over Northwind's systems of record, with structured output and tracing. Output: `build/tools/`

- [ ] Run 10 exceptions through each deployed model. Record tokens, latency and cost per call.
- [ ] Load the rate card into a SQL table. Create read-only SQL views for the agent.
- [ ] Build tools: `get_ticket` (OpenAPI), `get_po_and_receipts` and `get_invoice` (parameterized SQL), `check_tolerance` (rate card table, variance in code).
- [ ] Build investigator agent v0 in Agent Framework returning a Pydantic `ExceptionFinding` (cause, variance, evidence, recommended action, confidence).
- [ ] Extract invoice fields with Azure Content Understanding and compare with the spike.
- [ ] Build the same investigator as a Foundry prompt agent with an OpenAPI tool. Write what you gain and lose versus code.
- [ ] Turn on OpenTelemetry tracing to Application Insights and follow one exception end to end.

### 2.2 RAG over the file share

Contracts and policy become searchable, and every recommendation cites its clause. Output: `build/rag/`

- [ ] Sync `contracts/`, amendments and the policy manual from Azure Files to Blob with AzCopy, keeping vendor ID and confidentiality as metadata.
- [ ] Run the Import data wizard (RAG option) and note the data source, indexer, skillset and index it creates.
- [ ] Grant the managed-identity roles: Storage Blob Data Reader (Search to Storage), Cognitive Services OpenAI User (Search to the embedding model), Search Index Data Contributor and Search Service Contributor (Foundry to Search).
- [ ] Rebuild the index with chunks split by contract clause.
- [ ] Write 25 questions with known answers. Compare keyword, vector, hybrid and hybrid plus semantic ranker on top-3 hit rate.
- [ ] Add search to the investigator with a citation on every recommendation.
- [ ] Write a short note on what stays structured and is never embedded.

### 2.3 Advanced RAG and permissions

Several sources, query planning and permission-aware answers. Output: `build/advanced-rag/`

- [ ] Create a SharePoint site in the lab tenant for the AP policy.
- [ ] Create a Foundry IQ knowledge base over the contracts index and the SharePoint site (indexed source if you have no Microsoft 365 Copilot license).
- [ ] Ask compound questions with agentic retrieval at minimal, low and medium effort. Record quality, latency and cost.
- [ ] Restrict the confidential vendor's contract to an AP managers group and turn on ACL sync.
- [ ] Record the same question answered as a clerk and as a manager.
- [ ] Run groundedness, relevance and retrieval evaluators on the 25 questions, and the investigator on 20 golden-set exceptions.

### 2.4 MCP, memory and the workflow

The investigator becomes the full workflow with approvals, shared tools and reviewed memory. Output: `build/workflow/`

- [ ] Build a read MCP server (tickets, ERP views, rate card) and a write MCP server (`add_ticket_comment`, `set_ticket_status`, `append_tracker_row`, `draft_supplier_email`), both with OAuth. Optionally register them in a Foundry toolbox.
- [ ] Build the graph workflow: trigger, match and variance in code, extraction, investigator, resolver draft, approval routed by tier, write tools.
- [ ] Add checkpointing and show a pending approval surviving a restart.
- [ ] Build the same agents as a handoff orchestration. Write why the graph workflow fits this process better.
- [ ] Add Foundry memory for vendor facts, with clerk confirmation before storing, a time-to-live and a forget test.
- [ ] Write tracker rows through the Microsoft Graph Excel API, or move the tracker to a table with a Power BI report. Record your recommendation.
- [ ] Expose the investigator over A2A and call it from a stand-in procurement agent.
- [ ] Draw the workflow diagram.

### 2.5 Ship it

Hosted, triggered, used by the AP team, and measured against the baseline. Output: `build/ship/`

- [ ] Deploy the workflow as a Foundry hosted agent.
- [ ] Build a GitHub Actions pipeline: build, deploy, smoke test on 5 golden-set exceptions.
- [ ] Trigger the workflow from new tickets with Event Grid, a Function or a Logic App.
- [ ] Send approvals to clerks as Teams adaptive cards.
- [ ] Publish the investigator to Teams and Microsoft 365 Copilot.
- [ ] Build the business dashboard (handling time, share auto-prepared, approver overrides, cost per exception versus baseline) and the ops dashboard (requests, tokens, latency, tool calls, errors per agent).
- [ ] Rebuild the investigator in Copilot Studio with the same knowledge and an MCP tool. List what you can and cannot control.
- [ ] Run one quickstart from another cloud (Bedrock AgentCore, Vertex AI Agent Builder, OpenAI Agents SDK or LangGraph) and note the differences.
- [ ] Write the pilot readout for the sponsor.

## Part 3: Agent infrastructure, security and governance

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
- [ ] Send APIM, Foundry, Container Apps and Defender logs to Sentinel.
- [ ] Write two KQL rules: token spike per agent identity; approvals or ticket writes outside business hours.
- [ ] Run Perception Alert Triage and Attack Investigation if available. If not, map its red, blue and green agents to what you built.
- [ ] Compare AWS Bedrock Guardrails and Google Model Armor in one paragraph each.

### 3.7 Frameworks and customer handover

Close the engagement: a system the customer can run and a story leadership can approve. Output: `capstone/`

- [ ] Map NIST AI RMF functions, ISO/IEC 42001 clauses and OWASP agentic risks to the controls you built. Mark the gaps.
- [ ] Draw the reference architecture: discover, build, govern.
- [ ] Write the handover pack: results versus baseline, runbook (incidents, rollback, re-indexing, sponsor changes), open risks, owners at Northwind.
- [ ] Write the leadership one-pager: handling time, ASR, eval pass rate, agents with an owner, cost per exception.
- [ ] Record a 10-minute demo from process map to Sentinel alert.
