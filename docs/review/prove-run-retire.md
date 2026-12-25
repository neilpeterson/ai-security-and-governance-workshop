# Prove it, earn autonomy, run and retire

What happens after you choose an architecture. Held here for the build and governance guides. CAF is the Microsoft Cloud Adoption Framework.

| When | Produce |
|-------|---------|
| Prove it and agree on success | Pilot results; golden set, version 1; acceptance thresholds; one-page proposal |
| Earn autonomy | Autonomy plan: which categories may become automatic, and the evidence each needs |
| Run, review and retire | Runbook with owners, thresholds, suspension rules and review cadence |

## Prove it and agree on success

Until you test the riskiest steps, a design is only a guess.

- **Pilot the hardest steps early** on real samples, and let the numbers decide which model steps stay (CAF).
- **Freeze a golden set:** real past cases with confirmed outcomes, including tricky and hostile ones. See below.
- **Agree the bar:** an acceptance threshold per agent, and business metrics that decide go or no-go (CAF).
- **Make tools hard to misuse:** fixed parameters, clear descriptions, and nothing beyond what the step needs (Anthropic).

The proposal covers the problem, design, what stays human, risks, metrics and plan.

### The golden set

The golden set is an output of Prove it, not of the build. Every later evaluation runs against it: the spikes here, the release gate in CI, the evidence for autonomy and the regression runs in production. Thresholds agreed on cases nobody checked mean nothing.

Collection starts while you learn the work. Each case you work by hand, and each case a stakeholder walks you through, goes into the register with its real outcome. Breaking the process down adds edge cases for each step, and choosing the architecture uses the candidates to test the options. To prove it:

- **Confirm every outcome** with someone allowed to make that decision today. A historical outcome is only a candidate until then.
- **Check coverage:** every route, every model step, both sides of each approval threshold, every known trap and every case that must go to a person.
- **Treat disagreement as a finding.** Two qualified people labeling a case differently means an unwritten rule you haven't found.
- **Hold some back.** Tune on a development set and report on a held-out set.
- **Freeze version 1** and agree the thresholds against it.

Use the [golden set template](../delivery-templates/golden-set.md). [Proving the Northwind design](../../northwind-example/proposal/prove-it.md) is a worked example.

## Earn autonomy

At first, people approve every consequential action. Automate one narrow category at a time, once the data shows the system and people agree on it. Add every human override to the golden set as a new version, and make sure each category has its own cases before it becomes automatic.

Give each agent a stopping condition, such as a maximum number of steps, and show approvers its plan and evidence (Anthropic).

## Run, review and retire

Run an agent like any production system, with a few extra rules (CAF):

- Repeat evaluations on the golden set after any change to the model, prompt, tools or data, and add production failures and new case types to it.
- Monitor quality as well as uptime, because a healthy-looking agent can still give wrong answers.
- Delete memory once the business need or retention period ends.
- Name in advance who can suspend an agent, on what grounds, and who can restore it.
- Track cost per successful task. When an agent stops earning its keep, disable it and revoke its permissions.

## Further reading

- [Operational standards for AI agents](https://learn.microsoft.com/azure/cloud-adoption-framework/ai-agents/operational-standards): acceptance thresholds, testing, memory, suspension, cost and retirement
- [Test and evaluate](https://learn.microsoft.com/azure/well-architected/ai/test): golden datasets and validating agentic workflows
- [Responsible AI](https://learn.microsoft.com/azure/well-architected/ai/responsible-ai): safeguards such as auditing, RBAC and circuit breakers
