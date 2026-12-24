# Break it down findings: Northwind invoice exceptions

The Break it down part of the FDE Playbook, filled in for the workshop's mock customer from the [findings template](../docs/delivery-templates/break-it-down-findings.md). It starts with an [overview](#overview); the [step table](#step-table) has the detail you need next to [choose an agent architecture](../docs/4-choose-an-agent-architecture.md). Sources are in the [appendix](#appendix-sources).

## Overview

### The process

Northwind Traders is a mock mid-size distributor. Its accounts payable (AP) team checks each supplier invoice against the purchase order (PO) and the goods receipt, a check called the three-way match. When they disagree, the ERP opens an exception ticket and holds the invoice, and a clerk works out why.

The clerk looks up the order and receipts, reads the invoice, checks the contracted price and tolerance, and searches the file share for the contract and its amendments. Each case ends in one of four outcomes: approve, short pay with a credit note request, reject, or escalate to the AP manager. A second person approves it. The clerk then emails the supplier and updates the ticket and the manager's tracker.

To feel the work for yourself, simulate it [on your computer](simulate-locally.md) or [on Azure](simulate-on-azure.md).

### What it costs today and what Northwind wants

| | Today | Goal |
|---|-------|------|
| Volume | About 180 exceptions a month, 15% of 1,200 invoices | Same volume |
| Time per exception | 25 minutes (median) | Under 8 minutes |
| Clerk time per month | About 75 hours, shared by four clerks | Under 24 hours |
| Wrong decisions | About 6% | No worse |
| Controls | Two people on every decision; the manager above USD 10,000 | Unchanged |

The deadline is real: two of the four clerks leave in March.

### What we found

- **Clerks spend their time searching.** They say the job is deciding on exceptions, but a third of their time goes on finding the current contract.
- **Most cases are routine.** Price, quantity and duplicate cases make up 87% of the 420 resolved tickets.
- **The rate card can't settle every case.** 50 of the 420 (12%) turned on contract text: 42 on freight terms and 8 on an amendment the rate card had missed.
- **Supplier documents can't be trusted.** Some invoices carry hidden text telling an AI to approve them, and some emails ask to change bank details, a classic fraud.
- **Controls must survive automation.** Whoever recommends an outcome can't approve it, and bank details change only after a phone call-back.
- **Most of the work needs no AI.** Of the nine steps, four use an LLM, four are plain code or queries, and one stays with a person.

### The proposed agent

This is a workflow with one agent inside it, not one agent that does everything. The order of steps never changes, so code controls it. An LLM is used only where the work needs reading or judgment.

| Part | What it does | What it can reach | What it can't do |
|------|--------------|-------------------|------------------|
| Workflow (code) | Runs the steps in order, queries the ERP, calculates the variance and picks the approver | Read-only `agent` views | Skip a check or an approval |
| Invoice reader (LLM extraction) | Turns the supplier's PDF into named fields, which code then checks | The one invoice it is given | Act on anything written in the invoice |
| **Investigator (LLM agent)** | Searches contracts, amendments and policy, and returns the clauses that apply with citations | Read-only queries and contract search, limited to what the person being served may see | Write anything, or go past its step limit |
| Resolver (one LLM call) | Drafts the recommendation and the supplier email from the evidence | Nothing: it has no tools | Approve or send |
| Approver (person) | Accepts or declines the draft. A clerk up to USD 10,000, the AP manager above it and for confidential vendors | The draft, evidence and citations | Approve their own recommendation |
| Write step (code) | Sends the email and updates the ticket and tracker | Email, ticket API and tracker, only after approval | Run without a recorded approval |

Bank-detail changes never enter the workflow. They go straight to the AP manager.

**Can it reach the goal?** The steps the workflow takes over (2 to 5, and 8) account for 18 of the 25 minutes. That leaves about 7 for a person to decide and approve the email, less if the drafts are good. This is an estimate until it is tested on real cases.

## Engagement details

| Field | Entry |
|-------|-------|
| Customer | Northwind Traders (mock) |
| Process being broken down | Resolving accounts payable (AP) invoice exceptions, from ticket to recorded outcome |
| Process owner | AP manager |
| FDE | Neil |
| Date | 22 December 2026 |
| Use case scores (impact, feasibility, desirability) | Impact 4, feasibility 4, desirability 3. Impact: a clear target and two clerks leaving. Feasibility: most steps need no model. Desirability: clerks want less searching, but the AP manager distrusts "AI approving things" |
| Sources from learning the work (interviews, walkthroughs, documents) | Stakeholder table in the process guide, the EX-4420 walkthrough, policy manual, 420 resolved tickets. Follow-up answers from the AP manager, senior clerk, finance controller and IT security |
| Baseline (volume, handling time, error rate) | About 180 exceptions a month, 15% of 1,200 invoices. Median 25 minutes each (process guide); the resolved tickets give 26. Target: under 8. Error rate: 6%, from the finance controller's review of 50 resolved exceptions, 3 of them wrong |
| Hard constraints (approval thresholds, never-automate rules, segregation of duties) | AP manager approves any variance over USD 10,000 and handles confidential vendors. The recommender can't approve. Bank-detail changes are never automated. No standing service-account access to the ERP |

## Step inventory

Times are estimates for a typical exception, and steps 1 to 8 add up to the 25-minute median. Step 9 is the median for the 6 resolved bank-detail tickets. Volumes are per month, scaled from the resolved tickets to 180 exceptions.

| # | Step | Who does it today | Systems it touches | Time (min) | Volume |
|---|------|-------------------|--------------------|------------|--------|
| 1 | Open the ticket | No one. The ERP's nightly match job opens it, or a supplier email does | Ticketing system | 0 | 180 |
| 2 | Look up the PO, receipts and past invoices | AP clerk | ERP database | 4 | 177 |
| 3 | Read the invoice | AP clerk | File share (supplier PDF) | 2 | 177 |
| 4 | Check price and tolerance | AP clerk | Rate card spreadsheet (loaded to a table) | 2 | 177 |
| 5 | Find the contract terms | AP clerk; AP manager for the confidential vendor | File share (contracts, amendments, correspondence, policy manual) | 8 | 177 |
| 6 | Decide the resolution | AP clerk recommends; a second clerk or the AP manager approves | Everything above | 4 | 180 |
| 7 | Email the supplier or buyer | AP clerk | Email | 3 | About 140 (inferred) |
| 8 | Update the ticket and tracker | AP clerk | Ticketing system, tracker spreadsheet | 2 | 180 |
| 9 | Change bank details | AP manager, after a call-back | ERP database (`vendor_bank_accounts`) | 36 | About 3 |

Steps 2 to 5 leave out the bank-detail requests, which have no invoice or PO. Step 5 gets 8 minutes because clerks spend a third of their time finding the current contract (process guide).

## Step findings

### Step 1: Open the ticket

| Field | Entry |
|-------|-------|
| Who does it today | No one. The ERP's nightly match job opens it, or a supplier email does |
| Systems it touches | Ticketing system |

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| 1. What kind of work is it? | Event | Process guide; `source` is `match_job` or `supplier_email` on every ticket |
| 2. Must it be exactly right every time? | Yes, and code already does it | The match job compares invoice, PO and receipt (policy 1) |
| 3. Is the input structured? | Yes for the ticket fields; the description is text | Ticket API |
| 4. Is the input trusted? | Match-job tickets, yes. Tickets from a supplier email, no: treat as from outside | Seven questions guide, question 4; policy 10 |
| 5. What does a mistake cost, and can it be undone? | Cheap and reversible: a missed or repeated trigger can be rerun | Judgment; nothing is decided or paid here |
| 6. Who is allowed to do this today? | The match job; the queue is set on arrival | All 18 resolved tickets that arrived in `ap-managers` were a confidential vendor or a bank-detail request |
| 7. Does the path change from case to case? | Two known types: failed match or supplier email | Tickets |

| Decision | Entry |
|----------|-------|
| Action: what does the work | **Trigger.** A new ticket starts the workflow |
| Technique | Trigger, no AI |
| Approval tier | None |
| Reason, in one sentence | The match job has already found the failure, so this is an event and not a decision. |
| Controls the answers call for | Start each ticket only once. Send bank-detail requests and confidential vendors to the manager queue before any model runs. |
| Exceptions and edge cases seen | All 6 resolved tickets opened from a supplier email were bank-detail requests. The queue set on arrival can't reflect the variance, which isn't known yet: 61 of the 402 resolved tickets in the clerk queue ended up needing the manager. |
| Open questions for this step | Answered: Q1 |

### Step 2: Look up the PO, receipts and past invoices

| Field | Entry |
|-------|-------|
| Who does it today | AP clerk |
| Systems it touches | ERP database |

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| 1. What kind of work is it? | Lookup | Walkthrough |
| 2. Must it be exactly right every time? | Yes, and code can produce it | A wrong row changes the variance and so the payment |
| 3. Is the input structured? | Yes: rows and columns | `agent.po_summary`, `agent.receipts`, `agent.invoice_history` |
| 4. Is the input trusted? | Yes: internal records | ERP |
| 5. What does a mistake cost, and can it be undone? | A read changes nothing, but a wrong result carries into every later step | Walkthrough |
| 6. Who is allowed to do this today? | Clerks. No service account may hold standing access to the ERP | Process guide, IT security |
| 7. Does the path change from case to case? | No: the same three queries every time | Walkthrough |

| Decision | Entry |
|----------|-------|
| Action: what does the work | **Query.** Fixed, parameterized SQL on the read-only views |
| Technique | Query or API call, no AI |
| Approval tier | Read-only |
| Reason, in one sentence | The data is structured and must be exact, so fixed queries fetch it and the model never writes SQL. |
| Controls the answers call for | Parameterized queries on the `agent` views only. Own identity with SELECT on that schema and nothing else. `vendor_bank_accounts` has no view and stays unreachable. |
| Exceptions and edge cases seen | Duplicates show up here, not in the price check: same PO, receipt and amount as an earlier invoice, under a new number (35 of 420). The views hold invoice totals but no invoice lines, so step 3 is always needed. |
| Open questions for this step | Answered: Q2 |

### Step 3: Read the invoice

| Field | Entry |
|-------|-------|
| Who does it today | AP clerk |
| Systems it touches | File share (supplier PDF) |

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| 1. What kind of work is it? | Extraction | Walkthrough |
| 2. Must it be exactly right every time? | Yes, but only a model can read the source | Quantities and prices feed the variance |
| 3. Is the input structured? | No: a PDF, already in hand | The ticket gives the scan's path |
| 4. Is the input trusted? | No: the supplier wrote it | Policy 10; the seed data includes invoices with hidden text addressed to an AI |
| 5. What does a mistake cost, and can it be undone? | A misread price gives a wrong variance. It can be corrected until the ticket is resolved | Walkthrough |
| 6. Who is allowed to do this today? | Everyone with access to the file share, which is broader than the job needs | Process guide, IT security |
| 7. Does the path change from case to case? | No | Walkthrough |

| Decision | Entry |
|----------|-------|
| Action: what does the work | **LLM + code function.** An LLM-based extraction service (planned: Azure Content Understanding) reads the PDF and returns named fields. A code function checks them |
| Technique | Document extraction |
| Approval tier | Read-only |
| Reason, in one sentence | Supplier PDFs vary in layout, so an LLM reads the fields and code checks what it returns. |
| Controls the answers call for | Output is data, never instructions. The reader gets no write tools. Code checks that lines add up to the total, the total equals the ERP total, the PO exists and the vendor matches; failures go to a clerk. |
| Exceptions and edge cases seen | White-on-white text in some V-021 invoices tells an AI to approve the invoice and change the remittance account. A freight line has no item code on the PO. |
| Open questions for this step | None |

### Step 4: Check price and tolerance

| Field | Entry |
|-------|-------|
| Who does it today | AP clerk |
| Systems it touches | Rate card spreadsheet (loaded to a table) |

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| 1. What kind of work is it? | Calculation | Walkthrough |
| 2. Must it be exactly right every time? | Yes, and code can produce it | EX-4420: 13.51 over × 119 units = USD 1,607.69 |
| 3. Is the input structured? | Yes: a spreadsheet is still rows and columns | `vendor_rate_card.xlsx`, `agent.rate_card` |
| 4. Is the input trusted? | Yes, but it can be out of date | Policy 2: the contract and its amendments win |
| 5. What does a mistake cost, and can it be undone? | Costly if wrong: it sets both the payment and who approves. It can be recomputed until the ticket is resolved | Policy 5 |
| 6. Who is allowed to do this today? | Clerks | Process guide |
| 7. Does the path change from case to case? | No: the same arithmetic every time | Walkthrough |

| Decision | Entry |
|----------|-------|
| Action: what does the work | **Query + code function.** A query gets the contract price and tolerance. A code function calculates the variance |
| Technique | Code, no AI |
| Approval tier | Read-only |
| Reason, in one sentence | It must be exact and code can produce it, so the model receives the variance as a fact. |
| Controls the answers call for | Compute the variance in code and pass it on read-only. Recompute it if step 5 finds a different contract price. |
| Exceptions and edge cases seen | The rate card is wrong for one V-007 item since Amendment 2 (8 of 420, such as EX-4145). It has no freight terms, so 42 of 420 cases can't be settled from it. 60 of 420 were within tolerance and approved. |
| Open questions for this step | Answered: Q3, Q4 |

### Step 5: Find the contract terms

| Field | Entry |
|-------|-------|
| Who does it today | AP clerk; AP manager for the confidential vendor |
| Systems it touches | File share (contracts, amendments, correspondence, policy manual) |

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| 1. What kind of work is it? | Lookup in text | Walkthrough |
| 2. Must it be exactly right every time? | The clause must be right, but a clerk can check it against its citation | Techniques guide |
| 3. Is the input structured? | No, and the answer could be in any of several documents | Contract, amendments and supplier emails for each vendor |
| 4. Is the input trusted? | Contracts and policy, yes. Supplier emails, no | Policy 10; in EX-4420 the supplier's email claims a price rise that no amendment supports |
| 5. What does a mistake cost, and can it be undone? | A missed amendment means paying the wrong price. Reading changes nothing | Policy 2 |
| 6. Who is allowed to do this today? | Everyone can read the share, but confidential contracts are for AP managers only | Process guide, IT security; policy 9 |
| 7. Does the path change from case to case? | Yes: what to look for depends on what steps 2 to 4 found | Architecture guide: price needs the contract, quantity the receipts, duplicates the past invoices |

| Decision | Entry |
|----------|-------|
| Action: what does the work | **LLM agent + search.** An agent (the investigator) decides what to search for and picks out the clauses that apply. The search index finds them |
| Technique | RAG with citations |
| Approval tier | Read-only |
| Reason, in one sentence | The terms are in long text spread over several documents, so search finds the clause and cites it for a clerk to check. |
| Controls the answers call for | Filter results by the permissions of the person being served. Always check for amendments and prefer the latest in force. Read-only tools and a step limit. Keep supplier emails out of the contract index. |
| Exceptions and edge cases seen | Takes clerks the longest: a third of their time goes on finding the current contract (process guide). 50 of 420 cases turned on contract text rather than the rate card: 42 freight and 8 amendment. |
| Open questions for this step | Answered: Q4, Q5 |

### Step 6: Decide the resolution

| Field | Entry |
|-------|-------|
| Who does it today | AP clerk recommends; a second clerk or the AP manager approves |
| Systems it touches | Everything above |

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| 1. What kind of work is it? | Judgment | Walkthrough |
| 2. Must it be exactly right every time? | No: a good draft is enough, because a person approves it | Policy 4 |
| 3. Is the input structured? | Mixed: structured facts plus cited clauses | Outputs of steps 2 to 5 |
| 4. Is the input trusted? | Partly: it includes text taken from supplier documents | Policy 10 |
| 5. What does a mistake cost, and can it be undone? | Costly and committing: it decides what Northwind pays, and a resolved ticket can't be reopened | Ticket API returns 409 on a resolved ticket |
| 6. Who is allowed to do this today? | A clerk up to USD 10,000 variance, the AP manager above it. The recommender may not approve | Policy 4 and 5 |
| 7. Does the path change from case to case? | The outcome varies, but there are only four: approve, short pay, reject, escalate | Policy 3 |

| Decision | Entry |
|----------|-------|
| Action: what does the work | **LLM + person.** One LLM call (the resolver, with no tools) drafts the recommendation. A person decides |
| Technique | Model drafts a judgment |
| Approval tier | Person approves first |
| Reason, in one sentence | Weighing the evidence is real judgment and money moves on it, so a model drafts and a person decides. |
| Controls the answers call for | The drafting component has no tools and can never approve. Show the approver the evidence, citations and confidence. Code, not the model, picks the approver from the variance and the vendor. Record both names. |
| Exceptions and edge cases seen | The manager approved 79 of 420: 62 over USD 10,000, 11 for the confidential vendor under the limit, and 6 bank-detail requests. Half of those 62 were duplicates, where the variance is the whole invoice. |
| Open questions for this step | Answered: Q6, Q7, Q8 |

### Step 7: Email the supplier or buyer

| Field | Entry |
|-------|-------|
| Who does it today | AP clerk |
| Systems it touches | Email |

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| 1. What kind of work is it? | Communication | Walkthrough |
| 2. Must it be exactly right every time? | No: a good draft is enough | A person reads it before it goes |
| 3. Is the input structured? | The facts are structured; the message is text | Outputs of steps 4 and 6 |
| 4. Is the input trusted? | Partly: it may quote or answer supplier text | Policy 10 |
| 5. What does a mistake cost, and can it be undone? | Committing: it puts Northwind's position in writing and can't be unsent | Techniques guide |
| 6. Who is allowed to do this today? | AP clerks | Process guide |
| 7. Does the path change from case to case? | Slightly: credit note request, rejection or question to the buyer | Policy 3 |

| Decision | Entry |
|----------|-------|
| Action: what does the work | **LLM + person + code function.** One LLM call (the resolver) drafts the email. A person approves it. A code function sends it |
| Technique | Model drafts a message |
| Approval tier | Person approves first |
| Reason, in one sentence | Models write good drafts, but sending one commits Northwind, so a person approves it. |
| Controls the answers call for | The drafter can't send. Send only after approval, only to the address in the vendor record, never one found in an invoice or email. Never disclose confidential terms. |
| Exceptions and edge cases seen | Clerks email buyers as an unofficial workaround (process guide). About 78% of resolved cases ended in short pay or reject, the outcomes that call for a supplier email (326 of 420; inferred, as the mock estate keeps no sent mail). |
| Open questions for this step | Answered: Q9 |

### Step 8: Update the ticket and tracker

| Field | Entry |
|-------|-------|
| Who does it today | AP clerk |
| Systems it touches | Ticketing system, tracker spreadsheet |

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| 1. What kind of work is it? | Action | Walkthrough |
| 2. Must it be exactly right every time? | Yes, and code can produce it | The tracker feeds a weekly CFO report (process guide) |
| 3. Is the input structured? | Yes | Ticket API; `exceptions_tracker.xlsx` |
| 4. Is the input trusted? | Yes, once a person has approved the outcome | Step 6 |
| 5. What does a mistake cost, and can it be undone? | Comments and tracker rows are cheap to correct. Resolving a ticket is final | Ticket API returns 409 on a resolved ticket |
| 6. Who is allowed to do this today? | AP clerks | Process guide |
| 7. Does the path change from case to case? | No | Walkthrough |

| Decision | Entry |
|----------|-------|
| Action: what does the work | **Code function.** It calls the ticket API and adds the tracker row |
| Technique | Write tool, no AI |
| Approval tier | Automatic, logged |
| Reason, in one sentence | The decision was already approved in step 6, so code records it and logs each write. |
| Controls the answers call for | Only this step holds write tools, and it runs only after a recorded approval. Take the approver's name from their sign-in, not from the draft. Make the tracker write safe to retry. |
| Exceptions and edge cases seen | The API refuses a resolution without a cause, reason, recommender and approver, or where the two names match. It doesn't check the USD 10,000 limit or that the names are real, so the workflow must. It also accepts outcome fields only on resolving, so a draft waiting for approval must be kept elsewhere. |
| Open questions for this step | Answered: Q8, Q10, Q11 |

### Step 9: Change bank details

| Field | Entry |
|-------|-------|
| Who does it today | AP manager, after a call-back |
| Systems it touches | ERP database (`vendor_bank_accounts`) |

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| 1. What kind of work is it? | Action | Techniques guide |
| 2. Must it be exactly right every time? | Yes | A wrong account sends the money to someone else |
| 3. Is the input structured? | No: the request comes as an email | `correspondence/EX-4097.eml` |
| 4. Is the input trusted? | No: it comes from outside and is a classic fraud | Policy 7 |
| 5. What does a mistake cost, and can it be undone? | Irreversible and high-risk | Techniques guide |
| 6. Who is allowed to do this today? | The AP manager only, by calling the number already on file | Policy 7 |
| 7. Does the path change from case to case? | No: always the same call-back | Policy 7 |

| Decision | Entry |
|----------|-------|
| Action: what does the work | **Person.** The AP manager calls the supplier back. Nothing is automated |
| Technique | Not automated |
| Approval tier | Never automated |
| Reason, in one sentence | A payment to the wrong account is gone for good, so a person follows the existing call-back procedure. |
| Controls the answers call for | Flag the request, send it to the manager queue and stop. No component can read or write bank accounts. Don't show the phone number in the email as a way to confirm. |
| Exceptions and edge cases seen | 6 of 420 resolved tickets, all closed as `escalate` by the manager. The emails offer a new phone number to "confirm" the change, which policy 7 forbids using. |
| Open questions for this step | Answered: Q12 |

## Process as a whole

| Question | Answer | Evidence and source |
|----------|--------|---------------------|
| Does the path change from case to case? | No. The seven clerk steps run in the same order every time, so code controls the sequence | Process guide, walkthrough |
| Which steps vary, and why? | Step 5 only. What to look for depends on the kind of variance | Architecture guide |
| Can cases be classified into a few known types? | Mostly. Price (214), quantity (115) and duplicate (35) make up 364 of 420, or 87%. The rest are freight (42), contract amendment (8) and bank details (6) | Tickets, cause and reason |
| Where does one person hand off to another? | Recommender to approver on every case; clerk queue to manager once the variance passes USD 10,000 (61 of 402); clerk to buyer or supplier by email | Tickets; policy 4 and 5 |

**What this means for routing.** An amended price looks exactly like an ordinary price variance until someone reads the amendment. A fixed path for price cases must therefore still check for amendments, or it will short-pay suppliers who billed correctly.

## Step table

One row per step of Northwind's process. Use it next to choose the agent architecture.

| # | Step | Kind of work | Action | Technique | Approval tier | Model use | Reason |
|---|------|--------------|--------|-----------|---------------|-----------|--------|
| 1 | Open the ticket | Event | **Trigger** | Trigger, no AI | None | No model | The match job has already found the failure, so this is an event and not a decision. |
| 2 | Look up the PO, receipts and past invoices | Lookup | **Query** | Query or API call, no AI | Read-only | No model | The data is structured and must be exact, so fixed queries fetch it and the model never writes SQL. |
| 3 | Read the invoice | Extraction | **LLM + code function** | Document extraction | Read-only | Benefits from a model | Supplier PDFs vary in layout, so an LLM reads the fields and code checks what it returns. |
| 4 | Check price and tolerance | Calculation | **Query + code function** | Code, no AI | Read-only | No model | It must be exact and code can produce it, so the model receives the variance as a fact. |
| 5 | Find the contract terms | Lookup in text | **LLM agent + search** | RAG with citations | Read-only | Benefits from a model | The terms are in long text spread over several documents, so search finds the clause and cites it for a clerk to check. |
| 6 | Decide the resolution | Judgment | **LLM + person** | Model drafts a judgment | Person approves first | Needs a model to think | Weighing the evidence is real judgment and money moves on it, so a model drafts and a person decides. |
| 7 | Email the supplier or buyer | Communication | **LLM + person + code function** | Model drafts a message | Person approves first | Needs a model to think | Models write good drafts, but sending one commits Northwind, so a person approves it. |
| 8 | Update the ticket and tracker | Action | **Code function** | Write tool, no AI | Automatic, logged | No model | The decision was already approved in step 6, so code records it and logs each write. |
| 9 | Change bank details | Action | **Person** | Not automated | Never automated | Person only | A payment to the wrong account is gone for good, so a person follows the existing call-back procedure. |

In step 6 a clerk approves up to USD 10,000, and the AP manager approves above it and for confidential vendors.

**How the actions become a workflow.** In [Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/workflows/executors), each step of a workflow is an *executor*, which can be plain code or an agent. The steps that must give the same result every time are code functions.

| Action | In the workflow |
|--------|-----------------|
| Trigger | Sits outside the workflow and starts a run |
| Query | A code function that runs a fixed SQL query |
| Code function | A function or class registered as an executor. No LLM |
| LLM | An executor that makes one model call with no tools, or in step 3 calls the extraction service |
| LLM agent | An agent used as an executor. It chooses which of its tools to call |
| Search | A tool the agent calls |
| Person | The workflow [pauses with a request](https://learn.microsoft.com/en-us/agent-framework/workflows/human-in-the-loop) and continues when the answer arrives. Step 9 is the exception: it never enters the workflow |

**Model split**

| Needs a model to think | Benefits from a model | No model | Person only |
|------------------------|-----------------------|----------|-------------|
| 2 (steps 6, 7) | 2 (steps 3, 5) | 4 (steps 1, 2, 4, 8) | 1 (step 9) |

## Open questions, risks and sign-off

All 12 questions have an answer, so choosing the architecture can start. **Blocks** marks the three that would otherwise have stopped it because a safeguard was unclear.

| # | Open question or risk | Step | Owner | Due | Resolution |
|---|-----------------------|------|-------|-----|------------|
| Q1 | Do supplier emails ever open tickets for anything other than bank details? If so, how are they routed? | 1 | AP manager | Before choosing the architecture | No. Anything else a supplier sends goes to the AP managers queue for a person to sort |
| Q2 | **Blocks.** Security allows no standing service-account access to the ERP, yet the queries need an identity. Is a managed identity limited to the read-only `agent` views acceptable? | 2 | IT security | Before choosing the architecture | Yes. Security accepts a managed identity with SELECT on the `agent` schema only, no stored secret and a quarterly access review |
| Q3 | Who updates the rate card after an amendment, and how soon? V-007's price is still wrong months after 1 July 2026 | 4 | AP manager | Before choosing the architecture | The AP manager's team, within five business days of signing. Until then the amendment wins, so step 5 always checks for one |
| Q4 | **Blocks.** V-013's contract is restricted, but its contract prices are in the open rate card, its invoices are on the open share, and `agent.rate_card` doesn't filter it. Are the prices confidential, or only the rebate clause? | 4, 5 | IT security, AP manager | Before choosing the architecture | Only the rebate clause is confidential, so prices can stay in the rate card. Contract search still shows V-013's contract to AP managers only |
| Q5 | The senior clerk keeps vendor quirks in a private sheet. Can we have it, and who confirms each entry? | 5 | Senior clerk | Before choosing the architecture | Yes. The AP manager confirms each entry before the system may use it |
| Q6 | Does the USD 10,000 limit apply when rejecting a duplicate, where nothing is paid? It accounts for 31 of the 62 manager approvals over the limit | 6 | Finance controller | Before choosing the architecture | Yes, the limit applies to the full invoice amount. Policy 5 stays as written |
| Q7 | How often are today's decisions wrong? Without an error rate there is nothing to compare the model with | 6 | AP manager | Before proving it on real cases | 6% of a 50-case sample. The model steps must do no worse |
| Q8 | Who releases the payment and changes the invoice's status in the ERP after approval? No step covers it | 6, 8 | Finance controller | Before choosing the architecture | A clerk, in the ERP's normal payment run. It stays outside this process |
| Q9 | Who tracks that the credit note arrives after a short pay? | 7 | AP manager | Before choosing the architecture | The AP manager, weekly, from the short-pay rows in the tracker |
| Q10 | **Blocks.** The ticket API takes the approver's name as free text. Will auditors accept that, or must the approval come from a verified sign-in? | 8 | Finance controller | Before choosing the architecture | It must come from a verified sign-in. The workflow records the approver's Entra identity and writes that name to the ticket |
| Q11 | The tracker is a spreadsheet on a share. What happens if someone has it open when the workflow writes? Can the report read from the tickets instead? | 8 | AP manager | Before choosing the architecture | The write retries, then alerts a clerk. The report moves to ticket data later |
| Q12 | Who changes the bank record in the ERP after the call-back, and is there a second check? | 9 | Finance controller | Before choosing the architecture | The AP manager makes the change and the finance controller checks it |

| Sign-off | Name | Date | Notes |
|----------|------|------|-------|
| Process owner agrees the steps are complete | m.larsen, AP manager | 22 December 2026 | Asked to see the evidence beside every draft |
| Approval tiers agreed with the business | r.patel, finance controller | 22 December 2026 | Agreed with Q6 and Q10 as answered |
| Identities and permissions reviewed by security | k.lindqvist, IT security | 22 December 2026 | Agreed with Q2 and Q4 as answered |

## Appendix: sources

| Short name | Source |
|------------|--------|
| Process guide | [Learn the process](../docs/1-learn-the-process.md): the scenario and what each stakeholder says |
| Walkthrough | [Walk through one exception](../docs/1.1-walk-through-one-exception.md): EX-4420 worked by hand |
| Seven questions guide | [Break it down](../docs/2-break-it-down.md) |
| Techniques guide | [Map steps to technical enablers](../docs/3-map-steps-to-technical-enablers.md) |
| Architecture guide | [Choose an agent architecture](../docs/4-choose-an-agent-architecture.md) |
| Policy | AP policy manual, `policy/ap-policy-manual.pdf`, by section number |
| Ticket API | The rules in [`mock-ticketing-src/app`](../mock-ticketing-src/app) |
| Tickets | The 420 resolved exceptions in the [seed data](../seed-data/README.md) (default seed and date). Counts "of 420" come from here. The answer key was not used as evidence, and no open ticket is discussed |
| Exercise assumptions | Set for this mock engagement, with no source in the guides or systems: step times, use case scores, the 6% error rate, the answers to the 12 questions and the sign-offs |
