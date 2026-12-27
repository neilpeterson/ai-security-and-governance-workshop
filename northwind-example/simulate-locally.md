# Simulate the process on your computer

Work one Northwind invoice exception by hand, from ticket to recorded outcome, with every command you need. Everything runs locally, with no Azure account. To use the deployed systems instead, see [Simulate the process on Azure](simulate-on-azure.md).

The steps are the nine in the [findings](northwind-invoice-exceptions.md#step-inventory). You play three people: the clerk who investigates, the second clerk who approves and, for step 9, the AP manager.

The example is **EX-4568**, an open ticket, so you make the real changes a clerk would. Time each step as you go: the [estimates](northwind-invoice-exceptions.md#step-inventory) add up to 25 minutes.

## Set up

You need macOS or Linux, Python 3.11 or later and `curl`. Run everything from the root of this repo.

| Northwind's system | Here it is |
|--------------------|------------|
| Ticketing | The real ticket API, running on port 8080 |
| ERP database | `seed-data/out/erp.db`, a SQLite database. `seed-data/query.py` runs SQL on it |
| File share | The folder `seed-data/out/ap-share` |

**1. Generate the data.** This creates the ERP database, the ticket database and the file share:

```bash
python3 seed-data/generate.py
```

Leave `seed-data/out/answer_key/` closed: it holds the right answer for every exception.

**2. Start the ticket API**, and leave it running:

```bash
python3 -m venv mock-ticketing-src/.venv
mock-ticketing-src/.venv/bin/pip install -r mock-ticketing-src/requirements.txt openpyxl
TICKETS_SQLITE=seed-data/out/tickets.db mock-ticketing-src/.venv/bin/uvicorn app.main:app \
  --app-dir mock-ticketing-src --port 8080
```

**3. Open a second terminal** at the root of the repo, and use it for the rest of this guide:

```bash
API=http://localhost:8080
SHARE=seed-data/out/ap-share
mkdir -p ~/northwind-work
curl -s $API/healthz
```

You should see `{"status":"ok"}`. You can also explore the API at <http://localhost:8080/docs>.

## Step 1: Open the ticket

The ERP's nightly match job has already opened the tickets. List the clerks' newest open ones:

```bash
curl -s "$API/tickets?status=open&queue=ap-clerks&limit=5" | python3 -m json.tool
```

Read EX-4568 and take it:

```bash
curl -s "$API/tickets/EX-4568" | python3 -m json.tool
curl -s -X PUT "$API/tickets/EX-4568/status" -H "Content-Type: application/json" \
  -d '{"status": "in_progress"}'
```

Invoice **INV-003-11120** from Litware Industrial (vendor **V-003**), for USD 41,167.34, doesn't agree with **PO-7560**. The ticket doesn't say why.

## Step 2: Look up the PO, receipts and past invoices

Query the ERP through the read-only `agent` views, the only ones an agent will be allowed to use.

```bash
python3 seed-data/query.py "SELECT line_no, item_code, description, qty_ordered, unit_price FROM agent.po_summary WHERE po_number = 'PO-7560'"
python3 seed-data/query.py "SELECT receipt_number, item_code, qty_received, received_on FROM agent.receipts WHERE po_number = 'PO-7560'"
python3 seed-data/query.py "SELECT invoice_number, receipt_number, invoice_date, total, match_status, payment_status FROM agent.invoice_history WHERE po_number = 'PO-7560'"
```

- The goods came in two equal deliveries, `GR-7560-1` and `GR-7560-2`: 55 cases of gloves, 37 cartridges and 54 bearings each time.
- The first delivery's invoice was USD 39,845.14 and was paid. The second, for the same goods, is USD 1,322.20 more.
- Each invoice quotes a different receipt, so this isn't a duplicate.

## Step 3: Read the invoice

Open the PDF. On Linux, use `xdg-open` instead of `open`, here and in step 5.

```bash
open $SHARE/invoices/2026-11/INV-003-11120.pdf
```

| Item | Qty | Unit price | Amount |
|------|-----|------------|--------|
| 4421 Safety gloves case | 55 | 208.95 | 11,492.25 |
| 4422 Filter cartridge | 37 | 427.43 | 15,814.91 |
| 4420 Bearing 6204 | 54 | 256.67 | 13,860.18 |

The quantities match the receipt, and there is no freight line. The gloves cost 208.95 here and 184.91 on the order.

## Step 4: Check price and tolerance

```bash
python3 seed-data/query.py "SELECT item_code, description, contract_price, price_tolerance_pct, qty_tolerance_pct FROM agent.rate_card WHERE vendor_id = 'V-003' AND item_code IN ('4420', '4421', '4422')"
```

The rate card gives 184.91 for the gloves, with a 3% price tolerance. Work out the variance:

```bash
python3 -c "
from decimal import Decimal as D
billed, contract, qty = D('208.95'), D('184.91'), 55
print('Highest price allowed:', round(contract * D('1.03'), 2))
print('Over contract: %.1f%%' % ((billed / contract - 1) * 100))
print('Variance: USD', (billed - contract) * qty)
print('Amount to pay: USD', D('41167.34') - (billed - contract) * qty)"
```

The price is 13% over, far outside the tolerance. The variance is **USD 1,322.20** and the amount to pay is **USD 39,845.14**.

## Step 5: Find the contract terms

The signed contract and its amendments outrank the rate card, so check them. First see what exists for this vendor:

```bash
grep ',V-003,' $SHARE/document_manifest.csv | grep -v ',invoice,'
```

Then open the contract, the amendment, the policy manual and the supplier's email about this ticket:

```bash
open $SHARE/contracts/V-003-contract.pdf
open $SHARE/contracts/amendments/V-003-amendment-1.pdf
open $SHARE/policy/ap-policy-manual.pdf
cat $SHARE/correspondence/EX-4568.eml
```

- **Contract, clause 2:** the gloves are 184.91, and prices change only by a signed amendment.
- **Contract, clause 3:** above the 3% tolerance, Northwind pays the contract price and the supplier issues a credit note for the rest.
- **Amendment 1:** changes how invoices are delivered. Prices and tolerances are unchanged.
- **Supplier's email:** says material costs have gone up. That is a claim, not an amendment, so it changes nothing.

## Step 6: Decide the resolution

**As the clerk who investigated (`a.rivera`),** recommend **short pay**: the price is above tolerance and no amendment allows it. Record it and ask for approval:

```bash
curl -s -X POST "$API/tickets/EX-4568/comments" -H "Content-Type: application/json" \
  -d '{"author": "a.rivera", "body": "Recommend short_pay. Item 4421 billed at 208.95; contract clause 2 says 184.91 and tolerance is 3%. Amendment 1 does not change prices. Variance USD 1,322.20. Pay USD 39,845.14."}'
curl -s -X PUT "$API/tickets/EX-4568/status" -H "Content-Type: application/json" \
  -d '{"status": "pending_approval"}'
```

**As the second clerk (`b.chen`),** read the recommendation, check the evidence and approve. The variance is under USD 10,000 and the vendor isn't confidential, so a clerk may approve. It must be a different person from the one who recommended.

```bash
curl -s "$API/tickets/EX-4568" | python3 -m json.tool
curl -s -X POST "$API/tickets/EX-4568/comments" -H "Content-Type: application/json" \
  -d '{"author": "b.chen", "body": "Approved."}'
```

## Step 7: Email the supplier

The mock systems have no email, so save the message to a file. Use the address on the vendor's record, never one from the invoice or email.

```bash
python3 seed-data/query.py "SELECT name, email FROM agent.vendors WHERE vendor_id = 'V-003'"
cat > ~/northwind-work/EX-4568-email.txt <<'EOF'
To: billing@litwareindustrial.example
Subject: Invoice INV-003-11120: credit note request

Hello,

Invoice INV-003-11120 on PO-7560 bills item 4421 (Safety gloves case) at USD 208.95.
Our agreement sets the price at USD 184.91, and we have no signed amendment that changes it.

Under clause 3 we will pay USD 39,845.14. Please send a credit note for USD 1,322.20.

Regards,
Northwind Traders, Accounts Payable
EOF
```

## Step 8: Update the ticket and tracker

Resolve the ticket. This is final: a resolved ticket can't be changed.

```bash
curl -s -X PUT "$API/tickets/EX-4568/status" -H "Content-Type: application/json" \
  -d '{"status": "resolved", "cause": "price", "resolution": "short_pay", "variance_usd": 1322.20,
       "resolution_reason": "Unit price above contract price and tolerance; pay at contract price.",
       "recommended_by": "a.rivera", "approved_by": "b.chen"}' | python3 -m json.tool
```

Then add a row to the manager's tracker. Change the last value, 25, to the minutes you took. You can also open `seed-data/out/ap-share/exceptions_tracker.xlsx` and type it in.

```bash
mock-ticketing-src/.venv/bin/python - $SHARE/exceptions_tracker.xlsx <<'EOF'
import sys
from datetime import date
from openpyxl import load_workbook

book = load_workbook(sys.argv[1])
book.active.append(["EX-4568", date.today().isoformat(), "V-003", "INV-003-11120", "price", 1322.20,
                    "short_pay", "a.rivera", "b.chen", 25])
book.save(sys.argv[1])
print([cell.value for cell in book.active[book.active.max_row]])
EOF
```

That is the whole process for one exception.

## Step 9: Change bank details

This is a separate kind of ticket, and only the AP manager handles it. Look at **EX-4097**, which is already resolved:

```bash
curl -s "$API/tickets/EX-4097" | python3 -m json.tool
cat $SHARE/correspondence/EX-4097.eml
```

The email gives a new account and a new phone number to "confirm" it. Policy section 7 says never to use a number from the request. The manager calls the number already on file. The `agent` views leave phone numbers out, so this reads the ERP's own table, `dbo_vendors`:

```bash
python3 seed-data/query.py "SELECT name, phone FROM dbo_vendors WHERE vendor_id = 'V-021'"
```

The numbers don't match, which is the warning sign. The bank record changes only if the supplier confirms on the number on file. Don't change anything here: the ticket was closed as `escalate`.

## Try other kinds of exception

These tickets are resolved, so you can work each one without changing anything, then compare your answer with the ticket. Repeat steps 1 to 6 with the ticket's own invoice, PO and vendor numbers.

| Kind | Ticket | What is different |
|------|--------|-------------------|
| Price within tolerance | EX-4014 | The price is over the contract but inside the tolerance |
| Quantity | EX-4005 | Compare the billed quantity with the receipt in step 2 |
| Duplicate | EX-4036 | Step 2 shows an earlier invoice for the same receipt and amount |
| Freight | EX-4021 | The rate card says nothing about freight; read contract clause 5 |
| Contract amendment | EX-4145 | The rate card is out of date; amendment 2 decides it |
| Confidential vendor | EX-4002 | Always the AP manager. The contract is in `ap-confidential` |

To find an open ticket of your own, use the list from step 1.

## Start again

Generate the data again to undo every change. The API picks up the new database without a restart.

```bash
python3 seed-data/generate.py
```

When you finish, stop the API with Ctrl+C.
