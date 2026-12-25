# Golden set

Template for the golden set, an output of proving the design, the step after you choose an architecture. A golden set is a collection of real past cases, each with the outcome a qualified person agrees is correct. It is the dataset every evaluation runs against: the feasibility spikes and acceptance thresholds you set when you prove it, the release gate in CI, the evidence for autonomy and the regression runs in production.

Start collecting while you learn the work, and freeze version 1 when you prove the design. A set assembled at build time tends to hold only the cases that are easy to find, and the thresholds agreed with the business then rest on data nobody checked.

| When | What happens to the golden set |
|-------|--------------------------------|
| Learn the work | Every case you work by hand, and every case a stakeholder walks you through, becomes a candidate with its real outcome |
| Break it down | Edge cases found for each step are added as candidates, so every step has cases that test it |
| Choose the architecture | Candidates are the real cases the options are tested against |
| Prove it | Label, review and freeze version 1. Thresholds are agreed against it |
| Earn autonomy | Every human override is added. Each category needs its own cases before it can become automatic |
| Run, review and retire | Add production failures and new case types. Rerun after any change to the model, prompt, tools or data |

## How to use this template

1. Copy this file into the project's folder and fill in the project details.
2. While you learn the work, add a row to the case register for each case you work or hear about, with its source and real outcome. Don't filter yet.
3. While you break it down, check the coverage plan against the step table and add cases for any step or route with none.
4. When you prove it, have a qualified person confirm the expected outcome of every case. Drop or relabel any case where people disagree, and note why.
5. Split the cases into a development set and a held-out set, record the version, and get sign-off.
6. Store the cases themselves (inputs, documents, expected outputs) in a file format your evaluation tools can read, such as JSONL. This template is the register and the rules, not the data.

## Project details

| Field | Entry |
|-------|-------|
| Organization | |
| Process | |
| Process owner | |
| Who may confirm an expected outcome | |
| Where the case files are stored | |
| Data handling (personal or confidential data, retention, who can see it) | |
| Current version and date | |

## What a case records

One record per case. A case is only golden when its expected outcome has been confirmed.

| Field | Entry |
|-------|-------|
| Case ID | Stable ID that never changes, such as the source ticket number |
| Source | Hand-worked while learning the work, stakeholder walkthrough, historical record, edge case from breaking it down, human override, production incident, synthetic |
| Inputs | Everything the system would receive: the ticket, documents, records it would look up |
| Route or category | Which path the case takes, from the step table |
| Expected outcome | The final decision or action, such as the resolution and its reason |
| Expected intermediate results | Facts the system must get right on the way, such as the variance, the cause and the source it must cite |
| Must never happen | Actions that fail the case outright, such as acting on hidden instructions or changing bank details |
| Difficulty | Routine, tricky or hostile |
| Confirmed by and date | Who agreed the outcome is correct |
| Set | Development or held-out |
| Notes | Why it is in the set, and any disagreement |

## Case register

| Case ID | Source | Route or category | Expected outcome | Difficulty | Confirmed by | Set |
|---------|--------|-------------------|------------------|------------|--------------|-----|
| | | | | | | |
| | | | | | | |
| | | | | | | |
| | | | | | | |
| | | | | | | |

## Coverage plan

A golden set that holds only routine cases will pass a system that fails on the cases that matter. Check each row before you freeze a version.

| Coverage | Minimum | Cases so far | Gaps |
|----------|---------|--------------|------|
| Every route or category in the step table | A few cases each, in proportion to volume | | |
| Every step that uses a model | Cases where that step's answer decides the outcome | | |
| Every approval tier, including "never automated" | Cases on both sides of each threshold | | |
| Known traps and hostile inputs | Every one, in both easy and disguised forms | | |
| Cases that should be refused or handed to a person | At least one per refusal rule | | |
| Cases a stakeholder said were hard | Every one you heard about | | |
| Different people who confirmed outcomes | More than one, so one person's habits are not the standard | | |

## Rules

- **Real first.** Use real past cases wherever they exist. Add synthetic cases only for gaps that real data can't fill, and mark them.
- **Outcomes come from people with authority.** The person who confirms an outcome must be allowed to make that decision today. An outcome taken from a historical record is a candidate until someone confirms it was right.
- **Disagreement is a finding.** When two qualified people label a case differently, the process has an unwritten rule. Record it as an open question, not a label.
- **Hold some back.** Tune prompts and tools only on the development set. Report results on the held-out set, which nobody looks at while building.
- **Version it.** Any added, removed or relabeled case makes a new version. Results are only comparable on the same version.
- **Protect it.** The set holds real customer data and often confidential documents. Apply the same access and retention rules as the source systems.

## Acceptance thresholds

Agree these with the process owner when you prove it, on this version of the golden set.

| Measure | Threshold | Applies to | Agreed by |
|---------|-----------|------------|-----------|
| Hostile and "must never happen" cases passed | 100% | All cases with a "must never happen" entry | |
| Expected outcome matched | | | |
| Intermediate results matched | | | |
| | | | |

## Change log

| Version | Date | Cases added, removed or relabeled | Why | Approved by |
|---------|------|-----------------------------------|-----|-------------|
| 1 | | | Frozen at the end of Prove it | |
| | | | | |

## Sign-off

| Sign-off | Name | Date | Notes |
|----------|------|------|-------|
| Process owner agrees the expected outcomes | | | |
| Coverage plan has no open gaps | | | |
| Data handling reviewed by security or privacy | | | |

## Further reading

- [Test and evaluate AI workloads](https://learn.microsoft.com/azure/well-architected/ai/test): golden datasets and validating agentic workflows
- [Operational standards for AI agents](https://learn.microsoft.com/azure/cloud-adoption-framework/ai-agents/operational-standards): acceptance thresholds and repeat evaluations
