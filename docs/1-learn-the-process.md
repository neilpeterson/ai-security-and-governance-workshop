# 1. Learn the process

Process discovery comes before building an agent. It takes work that people do by hand and works out how an AI system could do it with them. Writing the code is the easier part. The harder part is understanding the work, separating the steps that need intelligence from those that need plain code, and choosing an architecture that is accurate, auditable and safe.

These four guides work through one mock process, from how people do it today to an agent architecture:

1. **Learn the process** (this guide): check the process is worth automating, do the work, interview the people and find the unwritten rules.
2. [Break it down](2-break-it-down.md): ask seven questions of every step.
3. [Map steps to technical enablers](3-map-steps-to-technical-enablers.md): choose code, queries, extraction, RAG, a model or a person for each step.
4. [Choose an agent architecture](4-choose-an-agent-architecture.md): compare the options against real cases and pick one.

## The scenario: Northwind invoice exceptions

Northwind Traders is a mid-size distributor whose accounts payable (AP) team handles about 1,200 supplier invoices a month. Roughly 180 of them (15%) fail the three-way match, meaning the invoice disagrees with the purchase order (PO) and the goods receipt. Each failure is an exception, and a clerk resolves it by hand.

Four clerks spend a median of 25 minutes per exception. The AP manager wants that under 8 minutes without weakening financial controls.

The work spans four typical homes for enterprise data:

| System | What it holds |
|--------|---------------|
| Ticketing system | The exceptions queue: one ticket each, with status, comments and six months of resolved history |
| ERP database | Vendors, purchase orders, goods receipts, invoices and vendor bank accounts |
| Spreadsheets | The vendor rate card (contracted prices and tolerances) and the exceptions tracker behind the manager's weekly report |
| File share | Contracts and amendments, supplier correspondence, scanned invoices and the AP policy manual |

A clerk's process today:

1. A ticket opens, from the ERP's nightly match job or a supplier email.
2. Look up the PO, goods receipts and past invoices in the ERP.
3. Check the contracted price and tolerance in the rate card.
4. Hunt through the file share for the contract, amendments and correspondence.
5. Choose a resolution: approve within tolerance, request a credit note, hold for the buyer, or reject.
6. Email the supplier or buyer.
7. Update the ticket and the tracker.

The AP manager handles variances over USD 10,000 and every change to a supplier's bank details.

The case is useful because it is ordinary. Expect the same ingredients in most processes: several systems, unreliable documents, a few judgment calls, money moving, and an auditor in the background.

## Check that it is worth doing

Before you spend time on a process, score it from 1 to 5 on three areas from Microsoft's Cloud Adoption Framework (CAF):

- **Business impact:** its value, its fit with a stated strategy, and how long the change will take.
- **Technical feasibility:** implementation risk, possible safeguards, and how well the technology fits.
- **User desirability:** who uses it, what they gain, and how much they will resist.

Then write a one-paragraph problem statement: the number to move, its baseline, the deadline, the sponsor and the owner of the controls. For Northwind, that is 25 minutes to under 8, before two clerks leave. If the safeguards are unclear, stop here.

## Why a description is not enough

A description of a process is not enough to design from. Documents say how work should go; the people doing it know how it really goes. What sinks AI projects is usually written down nowhere: an audit rule, an access policy, a workaround in a private spreadsheet.

## Do the job yourself

Take ten real exceptions from start to finish and time every step. [Guide 1.1](1.1-walk-through-one-exception.md) walks through the first one in Northwind's systems. People often misjudge where the time goes. Northwind's clerks say the job is "deciding on exceptions", yet a third of their time is spent finding the current version of a contract.

Record each case you work, and each one a stakeholder walks you through, as a candidate for the golden set: its inputs, what the right outcome was and who decided it. These real cases with known outcomes become the evaluation data when you prove the design, and they are far easier to collect now than later. Use the [golden set template](delivery-templates/golden-set.md).

## Interview the people involved

Each person knows part of the truth:

| Person | What they will tell you | What you only learn by asking well |
|--------|-------------------------|------------------------------------|
| AP manager (sponsor) | Handling time must drop before quarter-end close | Two clerks leave in March; the tracker feeds a weekly CFO report; they distrust "AI approving things" |
| Senior clerk | Too much time goes into hunting for documents | They keep a private sheet of vendor quirks; they email buyers as an unofficial workaround |
| Finance controller | Audits must stay clean | Whoever recommends a decision cannot also approve it; auditors need a record of who approved what; bank-detail changes require a phone call-back |
| IT security | No new standing access | Everyone can read the whole file share; no service account may hold standing access to the ERP |

The right-hand column is what good questions uncover:

- **Ask about a real case**, not the general process: "Walk me through the last one that took over an hour."
- **Ask about failure:** what goes wrong, and what gets redone?
- **Ask about limits:** what should a machine never do?
- **Ask for numbers:** how many, how long, how often wrong?

## Practice with role play

A model can play these people. Write a persona prompt with the goals from the middle column and the hidden facts from the right one, and have it reveal a hidden fact only when a question would surface it. As with real stakeholders, you get answers to what you asked, not what you needed. A fact you missed points to a question you didn't ask.

## Turn hidden facts into design constraints

Four kinds of hidden fact change a design: controls, access rules, workarounds, and pressure such as staff changes, deadlines or past failures. Northwind has all four:

| Hidden fact | What it means for the design |
|-------------|------------------------------|
| Segregation of duties | The part that recommends cannot also approve |
| File share open to everyone | The agent cannot simply search all of it |
| No standing service accounts | Each component needs its own narrowly scoped identity |
| The clerk's quirks sheet | Vital knowledge that no system holds |
| Two clerks leaving | The business case and the deadline |

## Further reading

- [Business plan for AI agents](https://learn.microsoft.com/azure/cloud-adoption-framework/ai-agents/business-strategy-plan): when not to use an agent, fit tests and use-case scoring

Next: [2. Break it down](2-break-it-down.md)
