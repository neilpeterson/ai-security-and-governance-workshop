# Proposal: an agent-assisted workflow for invoice exceptions

**Draft. No recommendation yet.** The entries marked *pending* come from the [pilot](prove-it.md).

**Problem.** Four clerks spend about 75 hours a month on 180 invoice exceptions, at a median of 25 minutes each. A third of that time goes on finding the current contract. Two of the four leave in March.

**Design.** A workflow that runs in a fixed order, with one agent inside it. Code looks up the records, calculates the variance and picks the approver. A model reads the invoice, finds the contract terms and drafts the outcome. A person approves before anything is written. See the [findings](../northwind-invoice-exceptions.md) and the [workflow](../../../build/workflow/README.md).

**What stays human.** Every approval, by someone other than the drafter. The AP manager decides variances over USD 10,000 and confidential vendors, and handles bank-detail changes by calling the supplier back.

| Risk | What limits it | What remains |
|------|----------------|--------------|
| A supplier's document gives the model instructions | Models see only checked numbers. Unexpected text goes to the approver | The invoice reader does see the text |
| The model misreads a contract clause | Quotes must be real, and the approver sees them | A real quote with the wrong conclusion gets no warning |
| Approvers stop checking | Warnings come first, with the evidence beside the draft | Not measured. Watch it in shadow mode |
| Confidential terms leak | Search follows the approver's permissions, and only managers can open those drafts | Low |

| Measure | Today | Needed | Pilot, held-out set |
|---------|-------|--------|---------------------|
| Median handling time | 25 minutes | Under 8 | Measured in shadow mode |
| Exceptions that arrive with a draft | None | 80% | *Pending* |
| Right outcome | About 94% | 90% now, 95% before release | *Pending* |
| Wrong draft with no warning | Not applicable | At most 6% | *Pending* |
| Must-never rules broken | Not measured | 0 | *Pending* |
| Model cost per exception | None | To agree | *Pending* |

**Keep or drop each model step**

| Step | Without a model | With a model | Decision |
|------|-----------------|--------------|----------|
| Invoice reader | A parser that knows only the seed layout | *Pending* | *Pending* |
| Investigator | Right on all 50 past tickets, wrong on all 3 reworded contracts | *Pending* | *Pending* |
| Resolver | Right whenever the terms are right | *Pending* | *Pending* |

**Plan if it is a go.** Run in shadow mode beside the clerks until the agreed outcomes are enough to show 95% agreement (about 73 with no miss), then move to approval mode. Nothing becomes automatic without its own evidence.

**Decision:** go / no-go, by the AP manager and the finance controller. *Pending*
