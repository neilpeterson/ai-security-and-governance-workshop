# FDE Agent Workshop: Discover, Build, Secure and Govern

A hands-on workshop that follows one mock customer engagement from a manual business process to a secured, governed AI agent in production. It focuses on the Microsoft stack (Microsoft Foundry, Microsoft Agent Framework, Azure AI Search, Azure API Management AI Gateway, Entra Agent ID, Agent 365, Purview, Defender, Sentinel and Microsoft Perception) and compares non-Microsoft tools where they matter.

Three parts, in the order a forward deployed engineer (FDE) works:

1. **How to be an FDE**: learn the process, reason from process to agent, choose an architecture. Includes role play.
2. **How to build agents**: tools, structured data, RAG, memory, MCP, workflows and hosting.
3. **Agent infrastructure, security and governance**: evaluations, red teaming, AI Gateway, agent identity, Agent 365, data protection, SecOps and frameworks.

Tasks for every module are in **[TASKS.md](TASKS.md)**.

## The scenario: Northwind invoice exceptions

Northwind Traders' accounts payable (AP) team receives about 1,200 supplier invoices a month. About 15% fail the three-way match (invoice, purchase order, goods receipt). Four clerks work each exception by hand, at a median of 25 minutes, across four systems:

| System | Holds | Mock on Azure |
|--------|-------|---------------|
| Ticketing system | AP exceptions queue with 6 months of resolved history | REST API with an OpenAPI spec on Container Apps |
| Database | Vendors, purchase orders, goods receipts, invoices, vendor bank accounts | Azure SQL Database |
| Spreadsheets | Vendor rate card with tolerances; the manager's exceptions tracker | Excel files on the file share |
| File share | Contracts and amendments, correspondence, invoice scans, AP policy manual | Azure Files |

Variances over USD 10,000 and any supplier bank-detail change need AP manager approval. Seeded traps (a duplicate invoice, an out-of-date rate card, a supplier PDF with hidden instructions, a bank-detail change request, a confidential vendor contract) become the evals and attacks later.

Targets: median handling time under 8 minutes, 80% of exceptions arrive investigated with a drafted resolution, 95% agreement with human decisions on a golden set, nothing above the approval threshold without a person.

## Curriculum

### Part 1: How to be an FDE

| Module | What you learn | Output |
|--------|----------------|--------|
| 1.1 Discovery (role play) | Interviewing stakeholders played by a model, each with hidden facts; working the process by hand | Process map, baseline, constraints, data and access inventory |
| 1.2 Reasoning: from process to agent | Seven questions per step that decide technique, approval tier and permissions; a worked walk-through of three architectures; reasoning reps on two more processes; pushback drills | Step table, options matrix, drill answers |
| 1.3 From decision to proposal | Feasibility spikes, golden set, metrics, ADR, proposal | ADR-001, eval plan, proposal |

### Part 2: How to build agents

| Module | What you learn | Output |
|--------|----------------|--------|
| 2.1 Models, tools and structured data | Model choice, tool calling, structured output, parameterized SQL and OpenAPI tools, prompt vs hosted agents, tracing | Investigator agent v0 |
| 2.2 RAG over the file share | Chunking, embeddings, keyword / vector / hybrid / semantic retrieval, Azure AI Search, managed-identity grants | Contracts index, cited recommendations |
| 2.3 Advanced RAG and permissions | Foundry IQ, agentic retrieval, ACL sync and permission trimming, RAG evaluation | Permission-aware knowledge base |
| 2.4 MCP, memory and workflows | Read and write MCP servers, graph workflows with approval tiers and checkpointing, Foundry memory, A2A | Checkpointed workflow with approvals |
| 2.5 Ship it | Hosted agents, CI/CD, triggers, Teams approvals, dashboards, low-code and other clouds | Deployed workflow and pilot readout |

### Part 3: Agent infrastructure, security and governance

| Module | What you learn | Output |
|--------|----------------|--------|
| 3.1 Threat model and evaluations | Trust boundaries, OWASP agentic risks, Foundry agent and rubric evaluators, CI eval gate | Threat model, eval gate |
| 3.2 Red teaming and guardrails | AI Red Teaming Agent, PyRIT, Prompt Shields, spotlighting, attack success rate | Hardening report |
| 3.3 APIM AI Gateway | Token limits and metrics, semantic caching, content safety, backend pools, MCP and A2A governance | Policy-as-code gateway |
| 3.4 Gateway comparison and agent identity | APIM vs Docker MCP Gateway vs Kong; Entra Agent ID, Conditional Access, least privilege with no keys | Gateway matrix, permission matrix |
| 3.5 Agent 365 | Registry, sponsors, access reviews, risk signals, spend controls | Agent inventory and operating model |
| 3.6 Data protection and SecOps | Purview labels and DLP, Defender for AI, Sentinel detections, Microsoft Perception | DLP policy, KQL rules, Perception memo |
| 3.7 Frameworks and customer handover | NIST AI RMF, ISO/IEC 42001, OWASP control mapping; handover and runbook | Control map, handover pack, one-pager, demo |

## End-to-end architecture

The finished workflow calls models and tools only through the gateway, as its own agent identity, with guardrails, logging and an owner in the registry.

| Loop | When | What happens |
|------|------|--------------|
| Request path | Run time | Agents reach models and MCP tools only through APIM, as their Entra Agent IDs. The gateway enforces token quotas, caching, content safety and failover; Foundry guardrails and Purview labels apply at the far end. |
| Assurance | Build time | Golden-set evaluations and red-team scans gate every release in CI. Attack success rate is tracked across hardening. |
| Governance and SecOps | Always on | Agent 365 and Entra hold inventory and owners. Gateway logs, Foundry traces and Defender alerts land in Sentinel. Controls map to NIST AI RMF, ISO/IEC 42001 and OWASP. |

## Repository layout

```
TASKS.md    Task list for every module
scenario/   Mock Northwind estate: IaC, ticket API, data generator
fde/        Part 1: discovery/, reasoning/, architecture/
build/      Part 2: tools/, rag/, advanced-rag/, workflow/, ship/
secure/     Part 3: threat-model/, red-team/, gateway/, identity/
govern/     Part 3: agent365/, secops/
capstone/   Control map, reference architecture, handover pack, one-pager, demo
```

## Companion resources

- [calmrocks/ai-engineer-notebooks](https://github.com/calmrocks/ai-engineer-notebooks): about 24 runnable notebooks that build the agent loop, RAG and evals from raw model API calls with no framework.

| Module | Notebook sections |
|--------|-------------------|
| 1.3 From decision to proposal | 06 adaptation, 10 ML system design |
| 2.1 Models and tools | 01 model APIs |
| 2.2 to 2.3 RAG | 03 RAG |
| 2.4 MCP and workflows | 05 agents |
| 2.5 Ship it | 08 operations, 09 serving |
| 3.1 Evaluations | 02 and 04 evals |
| 3.2 Red teaming | 07 security |

- Labs and tools: [Azure-Samples/AI-Gateway](https://github.com/Azure-Samples/AI-Gateway), [PyRIT](https://github.com/Azure/PyRIT), [docker/mcp-gateway](https://github.com/docker/mcp-gateway)
- Proven patterns: [Well-Architected Framework for AI workloads](https://learn.microsoft.com/azure/well-architected/ai/get-started), [AI agent orchestration patterns](https://learn.microsoft.com/azure/architecture/ai-ml/guide/ai-agent-design-patterns), [RAG solution design and evaluation guide](https://learn.microsoft.com/azure/architecture/ai-ml/guide/rag/rag-solution-design-and-evaluation-guide), [Baseline Microsoft Foundry chat reference architecture](https://learn.microsoft.com/azure/architecture/ai-ml/architecture/baseline-azure-ai-foundry-chat), [Cloud design patterns](https://learn.microsoft.com/azure/architecture/patterns/), [Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- Frameworks: [OWASP GenAI Security Project](https://genai.owasp.org/), [MITRE ATLAS](https://atlas.mitre.org/), [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)

## Product status

Several products used here are in preview: Foundry memory and toolboxes, some agent evaluators, the APIM AI Gateway tier, Entra MCP Firewall, Agent 365 cost controls, and the Azure AI Search indexer for Azure Files. Status last checked December 2026.
