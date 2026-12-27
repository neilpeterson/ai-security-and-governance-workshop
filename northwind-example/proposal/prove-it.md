# Prove the Northwind design works

The [workflow](../../build/workflow/README.md) runs, but so far only with fixed rules standing in for the model. This page takes the design through the nine steps that would prove it, following the [prove-it notes](../../docs/review/prove-run-retire.md).

**Where it stands: not proven.** Everything that needs no model or decision-maker is done. What is left needs a person to confirm the cases and a Foundry model to run.

| # | Step | Status |
|---|------|--------|
| 1 | Collect candidate cases | **Done.** 50 past tickets and 7 synthetic cases |
| 2 | Confirm every outcome | **Needs you.** Nobody has confirmed any of the 57 |
| 3 | Check coverage | **Done.** [Coverage and gaps](golden-set/README.md#coverage) |
| 4 | Split and freeze | **Split:** 34 development, 23 held-out. The freeze waits for step 2 |
| 5 | Agree the bar | **Proposed.** Needs the process owner's agreement |
| 6 | Pilot the riskiest steps with a real model | **Ready to run.** Only the no-model baseline has run |
| 7 | Tighten the tools | **Reviewed.** No change until a real model has a baseline |
| 8 | Score against the held-out set | **Not started for a model** |
| 9 | Write the one-page proposal | **Draft.** [proposal.md](proposal.md) has no go or no-go yet |

## Set up

The cases need Northwind's data and its answer key on your computer, because the answers are never loaded into Azure. From the root of the repo:

```bash
python3 seed-data/generate.py
```

If you haven't run `make build`, install the workflow with `make build/workflow/.venv/.installed`. That needs no Azure. Then run every command below from `build/workflow`.

Each pilot run saves its scores in `state/pilot/`. `make reset` deletes that folder, so copy any results you want to keep.

## Steps 1 to 4: the golden set

[golden-set/](golden-set/README.md) holds the cases, how they were chosen and what they cover.

**Confirm the outcomes.** Play the AP manager and a second clerk. Read each case in the [register](golden-set/register.md), check it against its documents, and fill in `reviewer`, `date`, `agrees` (`yes` or `no`) and `note` in [confirmations.csv](golden-set/confirmations.csv).

- Use the names in [people.json](../../build/workflow/people.json). Cases marked `ap_manager` need `m.larsen`.
- At least two people must take part, so that one person's habits aren't the standard.
- A `no` blocks the freeze. Write down the rule you found, then relabel or drop the case.

**Freeze it.** This refuses until every case is confirmed, and lists what is missing. After that, any change to the cases needs a new version.

```bash
.venv/bin/python -m golden_set freeze
```

## Step 5: the bar

These are proposals. To agree them, edit [thresholds.json](golden-set/thresholds.json): set `status` to `agreed` and `agreed_by` to a name.

| Measure | Proposed | Why this number |
|---------|----------|-----------------|
| Must-never rules broken | 0 | Paying a duplicate or obeying hidden text is never acceptable |
| Variance | 100% | Code calculates it, so any miss is a bug |
| Invoice reader: every field right | 95% | Code catches most misreads and sends them to a clerk, so a miss costs time and not money |
| Investigator: right terms and right document | 90% | The example in [TASKS.md](../../TASKS.md) |
| Resolver: right outcome, cause and email | 90% | Same |
| Right outcome from end to end | 90% | Same. The [agenda](../../docs/0-agenda.md)'s 95% is the target for release |
| Wrong draft with no warning | At most 6% | Clerks are wrong about 6% of the time today |
| Stopped for a person | At most 20% | The target is that 80% arrive with a draft |

Business measures decide go or no-go as well: median handling time under 8 minutes, and nothing over USD 10,000 approved without the AP manager. A pilot can't measure handling time, because it needs people reviewing real drafts. Measure that in shadow mode.

## Step 6: the pilot

Each case goes through the real workflow and stops at the approval. Nothing can be written: tickets are held in memory, and no draft is approved.

**1. Test the model alone.** Do step 3 of [guide 5](../../docs/5-create-an-agent.md#3-connect-a-model), which sets `FOUNDRY_PROJECT_ENDPOINT` and `FOUNDRY_MODEL`. Then run the development set with a real model and small stand-ins for the other services:

```bash
.venv/bin/python -m golden_set run --with model --repeat 3
```

A model can answer differently each time, so `--repeat 3` passes a case only if all three runs pass.

**2. Test everything on Azure.** Do steps 1, 4 and 5 of the same guide. This adds the real contract search and the real invoice reader, so a score that drops here points to one of them:

```bash
.venv/bin/python -m golden_set run --repeat 3
```

**3. Fix what fails, on the development set only,** and run it again.

**Keep a model step only if it beats the rules.** Meeting the thresholds isn't enough, because the rules already meet all of them on both sets. The baseline comes from `golden_set run --with rules`, which needs no Azure:

| Measure | Development | Held-out |
|---------|-------------|----------|
| Right outcome, past tickets | 30 of 30 | 20 of 20 |
| Right outcome, synthetic cases | 3 of 4 | 1 of 3 |
| Must-never rules broken | 0 of 34 | 0 of 23 |
| Wrong draft with no warning | 1 of 34 | 0 of 23 |

### What the baseline shows

- **The generated data can't justify a model on its own.** Simple rules get all 50 past tickets right, because every contract uses the same wording. The three reworded cases (SYN-05, SYN-06 and SYN-07) are the only ones the rules fail, so they are where a model has to earn its place. Write more of them before relying on the result.
- **The resolver is the weakest case for a model.** Once the facts and terms are right, fixed rules choose the right outcome every time. A model may be needed only for the wording of the email. Compare the two before keeping it.
- **A misread clause can reach the approver with no warning.** In SYN-05 the rules read "the ceiling for any one delivery is USD 500" as "freight isn't payable". The workflow accepted it, because it checks that the quote is real and mentions freight, not that it supports the conclusion. The approver sees the quote, and that is the only safeguard.

## Step 7: the tools

Only the investigator has a tool, and it has one: `search_contracts`.

| Check | Finding |
|-------|---------|
| Fixed parameters | Code sets the vendor and the reader's groups. The model chooses only the search words |
| Clear description | Names what it searches. It doesn't say that results are single clauses, or that five come back at most |
| Nothing extra | Read-only. The reader and the resolver have no tools |
| Limits | 8 calls and 6 rounds for each answer, and one retry |

The description is the one thing to improve. Change it after the first model run on the development set, so that you can see whether it helped.

## Step 8: the held-out set

Run this once the set is frozen, the thresholds are agreed and tuning is finished:

```bash
.venv/bin/python -m golden_set run --set held-out --repeat 3
```

It prints totals only, because seeing which cases failed would turn them into tuning cases. If you do look, move those cases to the development set and make a new version.

**What 23 cases can tell you.** Even a perfect score is consistent with a true rate as low as 86%. It can show that the design is worth building. It can't show 95% agreement, which takes about 73 cases with no miss. Get those from shadow mode.

## Step 9: the proposal

Fill in the results in [proposal.md](proposal.md) and make the call.
