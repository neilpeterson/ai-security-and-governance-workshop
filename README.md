# AI Agent Security and Governance Workshop

A hands-on, twelve-day lab workshop on building AI agents and then securing and governing them, with a focus on the Microsoft stack (Microsoft Foundry, Azure API Management AI Gateway, Entra Agent ID, Agent 365, Purview, Defender, Sentinel and Microsoft Perception) and comparisons with non-Microsoft tools where they matter.

The workshop is built around one idea: **build first, then attack, measure, harden and govern what you built.** Part 1 builds a single IT helpdesk agent end to end. Part 2 uses that same agent as the target for every security and governance lab, so each control maps to something you built yourself.

## Who it is for

Cloud and platform architects, security engineers and governance leads who need to speak credibly with agent builders and put guardrails around agents in production. The AI Gateway labs assume you already know APIM policies, products, backends and load balancing.

## How it works

- **12 lab days** in two parts. Each day is about 5 to 6 hours: 1 hour of reading, 4 to 5 hours of lab and 30 minutes writing up.
- **Every day ends in a deliverable** committed to this repo, so by the end the repo is a working reference implementation.
- **Each Part 1 day ends with a "talk track"**: the questions you should be able to answer when someone brings you an agent design.
- **Short on time?** Merge Days 11 and 12 and treat the Day 5 Copilot Studio lab as reading.

## End-to-end architecture

By Day 12 you have one reference stack in which every agent request is authenticated as an agent, governed at the gateway, filtered by guardrails, logged to SecOps and listed in a registry with an owner. It runs in three loops:

| Loop | When | What happens |
|------|------|--------------|
| Request path | Run time | Agents call models and MCP tools only through APIM, using Entra Agent IDs instead of keys. The gateway enforces token quotas, caching, content safety and failover; Foundry guardrails and Purview labels apply at the far end. |
| Assurance | Build time | Evaluations and red-team scans run in CI before release. Attack success rate (ASR) is tracked across hardening steps. |
| Governance and SecOps | Always on | Agent 365 and Entra hold the inventory and owners. Gateway logs, Foundry traces and Defender alerts land in Sentinel. Controls are mapped to NIST AI RMF, ISO/IEC 42001 and OWASP. |

## Curriculum

### Part 1: Agent building (Days 1 to 5)

Build an IT helpdesk agent in Python with Microsoft Agent Framework and Foundry, from model basics to a multi-agent system grounded with RAG and published to Teams.

| Day | Theme | Deliverable |
|-----|-------|-------------|
| 1 | Models, prompts and tool calling | Helpdesk agent v0 with tools, structured output and OpenTelemetry tracing |
| 2 | RAG fundamentals | Azure AI Search index and a keyword / vector / hybrid / semantic retrieval comparison |
| 3 | Advanced RAG: Foundry IQ and agentic retrieval | Permission-aware knowledge base and a RAG evaluation report |
| 4 | Memory, MCP and multi-agent workflows | Triage, knowledge and action agents with human approval and A2A |
| 5 | Ship it: hosting, Teams and Copilot, low-code, other clouds | Deployed hosted agent with CI/CD and a dashboard: the target for Part 2 |

### Part 2: Security and governance (Days 6 to 12)

Attack, measure, harden and govern the Part 1 agent.

| Day | Theme | Deliverable |
|-----|-------|-------------|
| 6 | Threat model and evaluations | Threat model mapped to OWASP agentic risks; CI evaluation gate |
| 7 | Red teaming and guardrails | Attack success rate before and after hardening (AI Red Teaming Agent, PyRIT, Prompt Shields) |
| 8 | APIM AI Gateway, advanced | Policy-as-code gateway for model, MCP and A2A traffic: token quotas, semantic caching, content safety, failover, chargeback |
| 9 | Gateway bake-off and Entra Agent ID | APIM vs Docker MCP Gateway vs Kong comparison; agents running on Entra identities with no shared keys |
| 10 | Agent 365 deep dive | Governed agent inventory with sponsors, access reviews, risk signals and cost controls |
| 11 | Purview, Defender, Sentinel and Microsoft Perception | DLP and labels honored by agents; Sentinel detections from your own attacks; Perception assessment |
| 12 | Governance frameworks and capstone | Control map (NIST AI RMF, ISO/IEC 42001, OWASP), reference architecture, leadership one-pager and recorded demo |

## Repository layout

Deliverables are organized by phase as the labs are completed:

```
build/      Part 1 agent building labs (day01 to day05)
secure/     Threat model, evals, red teaming, gateway and identity (day06 to day09)
govern/     Agent 365, data protection and SecOps (day10 to day11)
capstone/   Control map, reference architecture, one-pager and demo
```

## Prerequisites (Day 0)

Allow half a day before starting:

- An Azure subscription with a resource group per part and a **budget alert**.
- A Foundry project in a region that supports the cloud AI Red Teaming Agent (for example East US 2 or Sweden Central), with a GPT-4o-class judge model plus at least one OpenAI and one non-OpenAI model.
- A Log Analytics workspace and Application Insights, shared by Foundry, APIM and Sentinel.
- An APIM instance (Standard v2 or Premium v2); optionally the AI Gateway tier preview for comparison.
- Local tooling: Python 3.11, `azure-ai-projects>=2.8.0`, `azure-ai-evaluation[redteam]`, PyRIT, Docker Desktop with MCP Toolkit, Azure CLI, and Bicep or Terraform.
- For Agent 365 and Entra Agent ID labs: a Microsoft 365 tenant you fully control (developer sandbox or trial) with Agent 365 licenses and an Azure subscription in the same tenant. Day 10 includes a fallback lab if Agent 365 is not available.
- Clones of [Azure-Samples/AI-Gateway](https://github.com/Azure-Samples/AI-Gateway) and [docker/mcp-gateway](https://github.com/docker/mcp-gateway).

## Companion resources

- [calmrocks/ai-engineer-notebooks](https://github.com/calmrocks/ai-engineer-notebooks): about 24 runnable notebooks that build the agent loop, RAG and evals from raw model API calls with no framework. Use them as a warm-up or second pass to see what Agent Framework and Foundry do underneath.

| Workshop day | Notebook sections |
|--------------|-------------------|
| 1: Models and tool calling | 01 model APIs |
| 2 to 3: RAG | 03 RAG |
| 4: Agents and MCP | 05 agents |
| 5: Ship it | 08 operations, 09 serving |
| 6: Evaluations | 02 and 04 evals |
| 7: Red teaming | 07 security |
| Optional | 06 adaptation, 10 ML system design, 12 capstone |

- Labs and tools: [Azure-Samples/AI-Gateway](https://github.com/Azure-Samples/AI-Gateway), [PyRIT](https://github.com/Azure/PyRIT), [docker/mcp-gateway](https://github.com/docker/mcp-gateway)
- Frameworks: [OWASP GenAI Security Project](https://genai.owasp.org/), [MITRE ATLAS](https://atlas.mitre.org/), [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)

## A note on product status

Many of the products used here are new or in preview (Foundry memory and toolboxes, several agent evaluators, the APIM AI Gateway tier, Entra MCP Firewall, Agent 365 cost controls). Status was last checked in December 2026. Re-check anything marked preview before you start a lab.
