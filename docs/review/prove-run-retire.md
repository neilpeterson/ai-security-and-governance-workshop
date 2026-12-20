# Prove it, earn autonomy, run and retire

What happens after you choose an architecture. Held here for the build and governance guides. CAF is the Microsoft Cloud Adoption Framework.

| Stage | Produce |
|-------|---------|
| Prove it and agree on success | Pilot results; golden set; acceptance thresholds; one-page proposal |
| Earn autonomy | Autonomy plan: which categories may become automatic, and the evidence each needs |
| Run, review and retire | Runbook with owners, thresholds, suspension rules and review cadence |

## Prove it and agree on success

Until you test the riskiest steps, a design is only a guess.

- **Pilot the hardest steps early** on real samples, and let the numbers decide which model steps stay (CAF).
- **Collect a golden set:** past cases with known outcomes, including tricky and hostile ones.
- **Agree the bar:** an acceptance threshold per agent, and business metrics that decide go or no-go (CAF).
- **Make tools hard to misuse:** fixed parameters, clear descriptions, and nothing beyond what the step needs (Anthropic).

The proposal covers the problem, design, what stays human, risks, metrics and plan.

## Earn autonomy

At first, people approve every consequential action. Automate one narrow category at a time, once the data shows the system and people agree on it. Add every human override to the golden set.

Give each agent a stopping condition, such as a maximum number of steps, and show approvers its plan and evidence (Anthropic).

## Run, review and retire

Run an agent like any production system, with a few extra rules (CAF):

- Repeat evaluations after any change to the model, prompt, tools or data.
- Monitor quality as well as uptime, because a healthy-looking agent can still give wrong answers.
- Delete memory once the business need or retention period ends.
- Name in advance who can suspend an agent, on what grounds, and who can restore it.
- Track cost per successful task. When an agent stops earning its keep, disable it and revoke its permissions.

## Further reading

- [Operational standards for AI agents](https://learn.microsoft.com/azure/cloud-adoption-framework/ai-agents/operational-standards): acceptance thresholds, testing, memory, suspension, cost and retirement
- [Test and evaluate](https://learn.microsoft.com/azure/well-architected/ai/test): golden datasets and validating agentic workflows
- [Responsible AI](https://learn.microsoft.com/azure/well-architected/ai/responsible-ai): safeguards such as auditing, RBAC and circuit breakers
