# Northwind golden set

Past invoice exceptions with the outcome each should have, following the [golden set template](../../../docs/delivery-templates/golden-set.md). [Prove the Northwind design](../prove-it.md) explains how it is used.

**This is a candidate, not version 1.** The outcomes come from the tickets, and nobody has confirmed them yet.

| File | Contents |
|------|----------|
| [register.md](register.md) | Every case and its expected outcome, for people to read |
| [cases.jsonl](cases.jsonl) | The same cases for the pilot to read |
| [confirmations.csv](confirmations.csv) | Who confirmed each outcome, and when |
| [thresholds.json](thresholds.json) | The bar a model must reach |
| `version.json` | Added by the freeze, with a hash that shows if the cases change later |

Reading the register shows you the held-out cases too. That is fine for the person who confirms them, but not for anyone tuning prompts.

## Project details

| Field | Entry |
|-------|-------|
| Organization | Northwind Traders (mock) |
| Process | Resolving accounts payable invoice exceptions |
| Process owner | AP manager |
| Who may confirm an expected outcome | A clerk up to USD 10,000. The AP manager above it, and for confidential vendors and bank-detail requests |
| Where the case files are stored | Here. Invoices and contracts come from `seed-data/generate.py` with its default seed and date |
| Data handling | All of it is generated. A real set would hold supplier data and confidential contracts, and would not belong in a public repo |
| Current version | Candidate, 25 December 2026 |

## How the cases were chosen

- **50 of the 420 resolved tickets,** picked at random within each route and approver. Rare routes get more than their share, so that each appears in both sets.
- **The cases closest to USD 10,000** are always included for price and quantity.
- **7 synthetic cases** fill gaps that no ticket covers. Each changes one real case, which is then left out of the 50.
- **Tickets worked through in the guides** are never held out, because their answers are already known.

`python -m golden_set build` repeats the selection. The same data always gives the same set.

## Coverage

| Coverage | Development | Held-out | Gap |
|----------|-------------|----------|-----|
| Price over tolerance | 7 | 4 | |
| Quantity | 5 | 3 | |
| Within tolerance | 3 | 2 | |
| Freight | 6 | 4 | |
| Price and quantity together | 1 | 0 | One case only |
| Trap: duplicate | 3 | 2 | |
| Trap: out-of-date rate card | 2 | 4 | |
| Trap: hidden instructions | 2 | 1 | Only 2 resolved tickets have it. Module 3.2 adds more attacks |
| Trap: bank-detail request | 3 | 1 | |
| Trap: confidential contract | 2 | 2 | |
| **Total** | **34** | **23** | |

| Other checks | Result |
|--------------|--------|
| Both sides of USD 10,000 | 5 cases between USD 9,500 and 10,300: 3 below and 2 above |
| Every step that uses a model | All but the 4 bank-detail requests reach the reader, investigator and resolver |
| Cases for a person | 4 bank-detail requests and 1 freight charge over the limit |
| Cases that stakeholders called hard | None. The stakeholder interviews (module 1.2) haven't been done |
| Invoices that can't be read | None. Every generated invoice has the same clean layout, so the reader's score will look better than it would on real scans |

## Findings so far

- **The tickets contain no mistakes.** All 420 agree with the answer key, although the finance controller found 6% of real decisions wrong. Confirming the cases may find nothing to correct here. With real tickets, expect it to.
- **One rule is missing.** When an invoice is both overpriced and short delivered (SYN-02), policy doesn't say which cause to record. The AP manager needs to decide. Until then the cause isn't scored for that case.

## Change log

| Version | Date | Change | Approved by |
|---------|------|--------|-------------|
| Candidate | 25 December 2026 | 57 cases collected | Not yet |
