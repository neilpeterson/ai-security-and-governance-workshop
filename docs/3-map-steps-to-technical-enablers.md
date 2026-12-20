# 3. Map steps to technical enablers

Use the answers to the [seven questions](2-break-it-down.md) to pick a technique for each step, aiming for the least AI that does the job. Often that is none.

| Step | Touches | Kind of work | Technique | Approval tier |
|------|---------|--------------|-----------|---------------|
| Open the ticket | Ticketing system | Event | Trigger, no AI | None |
| Look up PO, receipts, past invoices | ERP database | Lookup | Parameterized queries on read-only views | Read-only |
| Read the invoice | File share (supplier PDF) | Extraction | Document extraction; output treated as untrusted | Read-only |
| Check price and tolerance | Spreadsheet (loaded to a table) | Calculation | Query plus code | Read-only |
| Find contract terms | File share (contracts) | Lookup in text | RAG with citations, permission-aware | Read-only |
| Decide the resolution | Everything above | Judgment | Model drafts a recommendation with evidence | Clerk approves; manager over USD 10,000 |
| Email supplier or buyer | Email | Communication | Model drafts | Approval to send |
| Update ticket and tracker | Ticketing system, spreadsheet | Action | Write tools | Automatic, logged |
| Change bank details | ERP database | Action | Not automated | Never |

Only two of the nine steps need a model to think: the decision and the email. Two more benefit from one (extraction and contract search), and five need none. That split is common, so show it early to any customer who expects "an AI agent" to do the whole job.

## Why each step landed where it did

- **Open the ticket.** The match job has already found the failure, so this is an event, not a decision. A new ticket triggers the process.
- **Look up the PO, receipts and past invoices.** This is structured data that must be exact, so use fixed queries such as `get_po_and_receipts(po_number)` on read-only views. The AI can choose which PO to look up but never writes SQL. Its reach stays small, results stay testable, and the bank-account table stays off limits.
- **Read the invoice.** Models and document-extraction services are good at pulling the number, lines, quantities and prices from a scanned PDF. But the supplier controls the page, including any hidden text addressed to an AI, so the output is only ever data and cannot trigger an action.
- **Check price and tolerance.** The rate card looks like a document but is really a table. Load it into the database, compute the variance in code, and give the model the result as a fact.
- **Find contract terms.** Contracts are long, unstructured and sometimes contradictory, as when an amendment changes a price mid-year. This is the one lookup that justifies RAG. Return clauses with citations a clerk can check. Because one vendor's contract is confidential, the search must show people only what they are allowed to see.
- **Decide the resolution.** Weighing the variance, contract, receipts and vendor history is real judgment. A model drafts a recommendation with evidence and a confidence level. Because mistakes cost money, a person approves it.
- **Email the supplier or buyer.** Models write good drafts, but sending one commits Northwind to a position, so approval comes first.
- **Update the ticket and tracker.** These writes are cheap and reversible, so they run automatically after approval, with a log entry for each.
- **Change bank details.** It looks like a routine update, but it is the classic invoice fraud, and a payment to the wrong account is gone for good. The system only flags the request and sends it to the manager's call-back procedure.

## Further reading

- [Application design](https://learn.microsoft.com/azure/well-architected/ai/application-design): application layers and security-trimmed grounding
- [Grounding data design](https://learn.microsoft.com/azure/well-architected/ai/grounding-data-design): preparing and indexing documents for RAG

Next: [4. Choose an agent architecture](4-choose-an-agent-architecture.md)
