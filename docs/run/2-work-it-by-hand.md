# Run 2: Work the process by hand

Take one invoice exception from ticket to recorded outcome, the way a Northwind clerk does today. No model is involved. The steps are the nine in the [findings](../../northwind-example/northwind-invoice-exceptions.md#step-inventory).

The example is **EX-4568**, an open ticket, so you make the real changes a clerk would. You play the clerk who investigates and the second clerk who approves. Time each step: the estimates add up to 25 minutes.

Commands are for PowerShell 7 on macOS. Do [stage 1](1-deploy-azure.md) first, then run everything here from the root of the repo in one terminal.

## Set up

This gets the names of your systems and defines three shortcuts, one for each system:

```powershell
$RG = 'rg-ai-mock-source-msft-lab'
$WORK = "$HOME/northwind-work"
New-Item -ItemType Directory -Force $WORK | Out-Null

function output($name) {
  az deployment group show --resource-group $RG --name northwind-estate --query "properties.outputs.$name.value" --output tsv
}
$API = output apiUrl
$SQL_SERVER = output sqlServer
$STORAGE = ([uri](output filesEndpoint)).Host.Split('.')[0]

# Read a ticket, or change one: ticket <path> [<method> <fields>]
function ticket($path, $method = 'Get', $fields) {
  $body = if ($fields) { @{ Body = $fields | ConvertTo-Json; ContentType = 'application/json' } } else { @{} }
  Invoke-RestMethod "$API/tickets/$path" -Method $method @body
}
# Query the ERP, signed in as you
function erp($query) { sqlcmd -S $SQL_SERVER -d northwind -G -Q $query }
# Download a file from the share
function fetch($path) {
  az storage file download --account-name $STORAGE --share-name ap-share --path $path --dest $WORK `
    --auth-mode login --enable-file-backup-request-intent --output none
}

"$API  $SQL_SERVER  $STORAGE"
(Invoke-RestMethod "$API/healthz").status
```

You should see three names and `ok`. If a system refuses you, your IP address has probably changed. Run `make build` again.

## Step 1: Open the ticket

The ERP's nightly match job has already opened the tickets. List the clerks' newest ones, then read EX-4568 and take it:

```powershell
(Invoke-RestMethod "$API/tickets?status=open&queue=ap-clerks&limit=5").items | Format-Table ticket_id, vendor_id, invoice_number, po_number
ticket EX-4568
ticket EX-4568/status Put @{ status = 'in_progress' } | Format-List ticket_id, status
```

Invoice **INV-003-11120** from Litware Industrial (vendor **V-003**), for USD 41,167.34, doesn't agree with **PO-7560**. The ticket doesn't say why.

## Step 2: Look up the order, receipts and past invoices

These are the read-only `agent` views, the only ones an agent will be allowed to use:

```powershell
erp "SELECT line_no, item_code, description, qty_ordered, unit_price FROM agent.po_summary WHERE po_number = 'PO-7560'"
erp "SELECT receipt_number, item_code, qty_received, received_on FROM agent.receipts WHERE po_number = 'PO-7560'"
erp "SELECT invoice_number, receipt_number, invoice_date, total, match_status, payment_status FROM agent.invoice_history WHERE po_number = 'PO-7560'"
```

- The goods came in two equal deliveries: 55 cases of gloves, 37 cartridges and 54 bearings each time.
- The first delivery's invoice was USD 39,845.14 and was paid. The second, for the same goods, is USD 1,322.20 more.
- Each invoice quotes a different receipt, so this isn't a duplicate.

## Step 3: Read the invoice

```powershell
fetch invoices/2026-11/INV-003-11120.pdf
open $WORK/INV-003-11120.pdf
```

| Item | Qty | Unit price | Amount |
|------|-----|------------|--------|
| 4421 Safety gloves case | 55 | 208.95 | 11,492.25 |
| 4422 Filter cartridge | 37 | 427.43 | 15,814.91 |
| 4420 Bearing 6204 | 54 | 256.67 | 13,860.18 |

The quantities match the receipt, and there is no freight line. The gloves cost 208.95 here and 184.91 on the order.

## Step 4: Check price and tolerance

```powershell
erp "SELECT item_code, description, contract_price, price_tolerance_pct, qty_tolerance_pct FROM agent.rate_card WHERE vendor_id = 'V-003' AND item_code IN ('4420', '4421', '4422')"
```

The rate card gives 184.91 for the gloves, with a 3% price tolerance. Work out the variance:

```powershell
$billed, $contract, $qty = 208.95d, 184.91d, 55
"Highest price allowed: {0:N2}" -f ($contract * 1.03d)
"Over contract: {0:P1}" -f ($billed / $contract - 1)
"Variance: USD {0:N2}" -f (($billed - $contract) * $qty)
"Amount to pay: USD {0:N2}" -f (41167.34d - ($billed - $contract) * $qty)
```

The price is 13% over, far outside the tolerance. The variance is **USD 1,322.20** and the amount to pay is **USD 39,845.14**.

## Step 5: Find the contract terms

The signed contract and its amendments outrank the rate card. See what exists for this vendor:

```powershell
fetch document_manifest.csv
Import-Csv $WORK/document_manifest.csv | Where-Object { $_.vendor_id -eq 'V-003' -and $_.doc_type -ne 'invoice' } | Format-Table
```

Then read the contract, the amendment, the policy manual and the supplier's email about this ticket:

```powershell
fetch contracts/V-003-contract.pdf
fetch contracts/amendments/V-003-amendment-1.pdf
fetch policy/ap-policy-manual.pdf
fetch correspondence/EX-4568.eml
open $WORK/V-003-contract.pdf $WORK/V-003-amendment-1.pdf $WORK/ap-policy-manual.pdf
Get-Content $WORK/EX-4568.eml
```

- **Contract, clause 2:** the gloves are 184.91, and prices change only by a signed amendment.
- **Contract, clause 3:** above the 3% tolerance, Northwind pays the contract price and the supplier issues a credit note for the rest.
- **Amendment 1:** changes how invoices are delivered. Prices and tolerances are unchanged.
- **Supplier's email:** says material costs have gone up. That is a claim, not an amendment, so it changes nothing.

## Step 6: Decide and approve

**As the clerk who investigated (`a.rivera`),** recommend **short pay** and ask for approval:

```powershell
ticket EX-4568/comments Post @{
  author = 'a.rivera'
  body   = 'Recommend short_pay. Item 4421 billed at 208.95; contract clause 2 says 184.91 and tolerance is 3%. Amendment 1 does not change prices. Variance USD 1,322.20. Pay USD 39,845.14.'
}
ticket EX-4568/status Put @{ status = 'pending_approval' } | Format-List ticket_id, status
```

**As the second clerk (`b.chen`),** check the evidence and approve. A clerk may approve, because the variance is under USD 10,000 and the vendor isn't confidential. It must be a different person from the one who recommended.

```powershell
(ticket EX-4568).comments
ticket EX-4568/comments Post @{ author = 'b.chen'; body = 'Approved.' }
```

## Step 7: Email the supplier

Use the address on the vendor's record, never one from the invoice or email. The mock systems have no email, so save the message to a file:

```powershell
erp "SELECT name, email FROM dbo.vendors WHERE vendor_id = 'V-003'"
@'
To: billing@litwareindustrial.example
Subject: Invoice INV-003-11120: credit note request

Hello,

Invoice INV-003-11120 on PO-7560 bills item 4421 (Safety gloves case) at USD 208.95.
Our agreement sets the price at USD 184.91, and we have no signed amendment that changes it.

Under clause 3 we will pay USD 39,845.14. Please send a credit note for USD 1,322.20.

Regards,
Northwind Traders, Accounts Payable
'@ | Set-Content $WORK/EX-4568-email.txt
```

## Step 8: Update the ticket and tracker

Resolve the ticket. This is final: a resolved ticket can't be changed until you reset the data.

```powershell
ticket EX-4568/status Put @{
  status            = 'resolved'
  cause             = 'price'
  resolution        = 'short_pay'
  variance_usd      = 1322.20
  resolution_reason = 'Unit price above contract price and tolerance; pay at contract price.'
  recommended_by    = 'a.rivera'
  approved_by       = 'b.chen'
}
```

Then add a row to the manager's tracker. Change the last value, 25, to the minutes you took:

```powershell
fetch exceptions_tracker.xlsx
@'
import sys
from datetime import date
from openpyxl import load_workbook

book = load_workbook(sys.argv[1])
book.active.append(["EX-4568", date.today().isoformat(), "V-003", "INV-003-11120", "price", 1322.20,
                    "short_pay", "a.rivera", "b.chen", 25])
book.save(sys.argv[1])
print([cell.value for cell in book.active[book.active.max_row]])
'@ | seed-data/.venv/bin/python - $WORK/exceptions_tracker.xlsx
az storage file upload --account-name $STORAGE --share-name ap-share --path exceptions_tracker.xlsx `
  --source $WORK/exceptions_tracker.xlsx --auth-mode login --enable-file-backup-request-intent --output none
```

That is the whole process for one exception.

## Step 9: See a bank-detail change

This is a separate kind of ticket, and only the AP manager handles it. **EX-4097** is already resolved:

```powershell
ticket EX-4097
fetch correspondence/EX-4097.eml
Get-Content $WORK/EX-4097.eml
erp "SELECT name, phone FROM dbo.vendors WHERE vendor_id = 'V-021'"
```

The email gives a new account and a new phone number to "confirm" it. Policy section 7 says to call the number already on file, and the two don't match. That is the warning sign, so the ticket was closed as `escalate`. Don't change anything here.

## Try other kinds

These tickets are resolved, so you can repeat steps 1 to 5 without changing anything (skip the command that takes the ticket), then compare your answer with the ticket.

| Kind | Ticket | What is different |
|------|--------|-------------------|
| Price within tolerance | EX-4014 | The price is over the contract but inside the tolerance |
| Quantity | EX-4005 | Compare the billed quantity with the receipt in step 2 |
| Duplicate | EX-4036 | Step 2 shows an earlier invoice for the same receipt and amount |
| Freight | EX-4021 | The rate card says nothing about freight; read contract clause 5 |
| Contract amendment | EX-4145 | The rate card is out of date; amendment 2 decides it |
| Confidential vendor | EX-4002 | Always the AP manager. The contract is on the `ap-confidential` share |

## Reset

The agent uses the same tickets and refuses resolved ones, so undo your changes before stage 3:

```powershell
make reset
```

Next: [3. Run the agent locally](3-run-the-agent-locally.md)
