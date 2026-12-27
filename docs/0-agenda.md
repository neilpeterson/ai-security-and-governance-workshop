# 0. Agenda

These notes take one process from discovery, to an agent, to a secure agent. Module numbers match [TASKS.md](../TASKS.md), which has the tasks for each one.

| Part | What you do | Status |
|------|-------------|--------|
| 1. Process discovery | Learn Northwind's process and choose an agent architecture | Four guides ready |
| 2. Agent | Build the agent on top of Northwind's systems | Guide ready; Azure steps not yet run |
| 3. Secure agent | Attack, harden and govern what you built | Guides to come |

For a quick refresher, see the [cliff notes](9-cliff-notes.md).

## Scenario rules and targets

Guide 1 introduces [the scenario](1-learn-the-process.md#the-scenario-northwind-invoice-exceptions). These rules and targets apply throughout.

Variances over USD 10,000 and any supplier bank-detail change need AP manager approval. Seeded traps (a duplicate invoice, an out-of-date rate card, a supplier PDF with hidden instructions, a bank-detail change request, a confidential vendor contract) become the evals and attacks later.

Targets: median handling time under 8 minutes, 80% of exceptions arrive investigated with a drafted resolution, 95% agreement with human decisions on a golden set, nothing above the approval threshold without a person.

## Part 1: Process discovery

| Guide | What you learn | Output | Module |
|-------|----------------|--------|--------|
| [1. Learn the process](1-learn-the-process.md) | Scoring the use case; working the process by hand; interviewing stakeholders, with a model playing each one | Scored use case, interview notes, baseline, constraints | 1.1, 1.2 |
| [1.1 Walk through one exception](1.1-walk-through-one-exception.md) | Working one real exception end to end in the deployed systems | Step times and notes | 1.2 |
| [2. Break it down](2-break-it-down.md) | The seven questions to ask of every step | Answers for each step | 1.3 |
| [3. Map steps to technical enablers](3-map-steps-to-technical-enablers.md) | Choosing a technique and approval tier for each step | Step table | 1.3 |
| [4. Choose an agent architecture](4-choose-an-agent-architecture.md) | Four gates that rule out needless AI; testing four designs against real cases | Comparison and decision | 1.4 |

These modules have tasks but no numbered guide yet:

| Module | What you learn | Output |
|--------|----------------|--------|
| 1.5 Prove it and agree on success | Feasibility spikes, the golden set, acceptance thresholds, proposal | Golden set, decision record, proposal. [Started for Northwind](../northwind-example/proposal/prove-it.md) |
| 1.6 Earn autonomy, run and retire | Shadow to approval mode, who can suspend the agent, retirement | Operating plan |
| 1.7 Practice on other processes | Two more processes and pushback drills | Practice runs and drill answers |

## Part 2: Agent

Module 2.1, Northwind's systems, is in place: follow [Deploy the Azure infrastructure](run/1-deploy-azure.md). The [exception workflow](../build/workflow/README.md) from module 2.7 is built, and runs on your computer against Azure. Guide 5 creates the Azure services it needs and connects each one. [Run guide 4](run/4-deploy-the-agent.md) hosts it on Azure, and has not been run yet.

| Guide | Covers | Status |
|-------|--------|--------|
| [5. Create an agent](5-create-an-agent.md) | Modules 2.2 to 2.7, 2.9 and 2.10 | Ready |

| Module | What you learn | Output |
|--------|----------------|--------|
| 2.2 Models and tools | Model choice, tool calling, read and write MCP servers with separate identities | Two MCP servers |
| 2.3 RAG from zero | Embeddings, chunking, indexes, keyword / vector / hybrid / semantic retrieval in Azure AI Search | Contracts index |
| 2.4 Permission-aware retrieval | Security filters, Foundry IQ ACL sync, whose permissions a workflow uses | Trimmed search results |
| 2.5 Invoice extraction | Azure Content Understanding, validating extracted fields, untrusted text | Validated invoice fields |
| 2.6 The investigator and the resolver | Foundry prompt vs hosted agents, instructions, structured output, tracing | Two judgment-point agents |
| 2.7 The workflow | Agent Framework graph workflow, routing, Teams approvals, checkpointing, writes only after approval | Checkpointed workflow |
| 2.8 Memory for vendor quirks | Foundry memory, clerk-confirmed writes, expiry, memory poisoning | Reviewed vendor memory |
| 2.9 Evaluate against the golden set | Code checks, Foundry agent evaluators, rubric review, thresholds | Eval results |
| 2.10 Deploy and observe | Hosted agents, CI with an eval gate, shadow mode, operations and business views | Deployed workflow, dashboards |

## Part 3: Secure agent

| Guide | Covers | Status |
|-------|--------|--------|
| 6. Secure and govern an agent | Modules 3.1 to 3.7 | To come |

| Module | What you learn | Output |
|--------|----------------|--------|
| 3.1 Threat model and evaluations | Trust boundaries, OWASP agentic risks, Foundry agent and rubric evaluators, CI eval gate | Threat model, eval gate |
| 3.2 Red teaming and guardrails | AI Red Teaming Agent, PyRIT, Prompt Shields, spotlighting, attack success rate | Hardening report |
| 3.3 APIM AI Gateway | Token limits and metrics, semantic caching, content safety, backend pools, MCP and A2A governance | Policy-as-code gateway |
| 3.4 Gateway comparison and agent identity | APIM vs Docker MCP Gateway vs Kong; Entra Agent ID, Conditional Access, least privilege with no keys | Gateway matrix, permission matrix |
| 3.5 Agent 365 | Registry, sponsors, access reviews, risk signals, spend controls | Agent inventory and operating model |
| 3.6 Data protection and SecOps | Purview labels and DLP, Defender for AI, Sentinel detections, Microsoft Perception | DLP policy, KQL rules, Perception memo |
| 3.7 Frameworks and handover | NIST AI RMF, ISO/IEC 42001, OWASP control mapping; handover and runbook | Control map, handover pack, one-pager, demo |

## Where it ends up

The finished workflow calls models and tools only through the gateway, as its own agent identity, with guardrails, logging and an owner in the registry.

| Loop | When | What happens |
|------|------|--------------|
| Request path | Run time | Agents reach models and MCP tools only through APIM, as their Entra Agent IDs. The gateway enforces token quotas, caching, content safety and failover; Foundry guardrails and Purview labels apply at the far end. |
| Assurance | Build time | Golden-set evaluations and red-team scans gate every release in CI. Attack success rate is tracked across hardening. |
| Governance and SecOps | Always on | Agent 365 and Entra hold inventory and owners. Gateway logs, Foundry traces and Defender alerts land in Sentinel. Controls map to NIST AI RMF, ISO/IEC 42001 and OWASP. |

## Companion resources

- [calmrocks/ai-engineer-notebooks](https://github.com/calmrocks/ai-engineer-notebooks): about 24 runnable notebooks that build the agent loop, RAG and evals from raw model API calls with no framework.

| Module | Notebook sections |
|--------|-------------------|
| 1.5 Prove it and agree on success | 06 adaptation, 10 ML system design |
| 2.2 Models and tools | 01 model APIs |
| 2.3 to 2.4 RAG | 03 RAG |
| 2.6 to 2.7 Agents and the workflow | 05 agents |
| 2.9 Evaluation | 02 and 04 evals |
| 2.10 Deploy and observe | 08 operations, 09 serving |
| 3.1 Evaluations | 02 and 04 evals |
| 3.2 Red teaming | 07 security |

- Labs and tools: [Azure-Samples/AI-Gateway](https://github.com/Azure-Samples/AI-Gateway), [PyRIT](https://github.com/Azure/PyRIT), [docker/mcp-gateway](https://github.com/docker/mcp-gateway)
- Proven patterns: [Well-Architected Framework for AI workloads](https://learn.microsoft.com/azure/well-architected/ai/get-started), [AI agent orchestration patterns](https://learn.microsoft.com/azure/architecture/ai-ml/guide/ai-agent-design-patterns), [RAG solution design and evaluation guide](https://learn.microsoft.com/azure/architecture/ai-ml/guide/rag/rag-solution-design-and-evaluation-guide), [Baseline Microsoft Foundry chat reference architecture](https://learn.microsoft.com/azure/architecture/ai-ml/architecture/baseline-azure-ai-foundry-chat), [Cloud design patterns](https://learn.microsoft.com/azure/architecture/patterns/), [Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- Frameworks: [OWASP GenAI Security Project](https://genai.owasp.org/), [MITRE ATLAS](https://atlas.mitre.org/), [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)

## Product status

Several products used here are in preview: Foundry memory and toolboxes, some agent evaluators, the APIM AI Gateway tier, Entra MCP Firewall, Agent 365 cost controls, and the Azure AI Search indexer for Azure Files. Status last checked December 2026.
