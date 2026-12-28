# Stage 2: Work an invoice exception by hand

Play the investigating clerk and the approving clerk for Northwind ticket **EX-4568**. These scripts work against your deployed lab: they update the ticket and the shared tracker. They do not send email, make payments, or reset the data.

## Run the walkthrough

From the **repository root**, run this. If you deployed to another resource group, use its name:

```powershell
pwsh -File ./workshop/run/stage2/run.ps1 -ResourceGroup rg-ai-mock-source-msft-lab
```

Use PowerShell 7 on macOS, keep your Azure CLI session signed in, and use the same public IP allowed by the deployment. The scripts use the ODBC driver and `seed-data/.venv` from `make build`; they don't need `sqlcmd`. By default the runner uses the current subscription and saves downloads and the email draft in `~/northwind-work`. Pass `-Subscription <id>` or `-WorkDir <path>` to override those defaults.

Press Enter to start each step, or type `stop` at a step prompt to leave the walkthrough. Stopping does not undo earlier changes.

| Step | Script | What you do |
|---|---|---|
| 0 | `00-connect.ps1` | Read deployment outputs, check API health and open-ticket count, and prepare the local work folder. |
| 1 | `01-take-ticket.ps1` | Read EX-4568, mark it in progress, and start timing. |
| 2 | `02-check-order.ps1` | Compare purchase order PO-7560 with its receipts and invoice history. |
| 3 | `03-read-invoice.ps1` | Download and open the invoice PDF; check the quantity and price for item 4421. |
| 4 | `04-check-price.ps1` | Look up the contract rate and calculate the variance and amount to pay. |
| 5 | `05-read-terms.ps1` | Review the contract, amendment, policy, and supplier email. |
| 6 | `06-review.ps1` | Record the recommendation. Review it as the second clerk and type `APPROVE` only if you agree. |
| 7 | `07-draft-email.ps1` | Look up the vendor's address and save the credit-note request locally. |
| 8 | `08-record.ps1` | Type `RESOLVE` to finalize the ticket, then record elapsed time in the shared tracker. Resolution is final until a lab reset. |
| 9 | `09-inspect-bank-request.ps1` | Inspect a separate, already-escalated bank-detail request (EX-4097) without modifying it. |

## Run individual steps

Instead of using the runner, open `pwsh` at the repo root and run **one line at a time**. Keep the same terminal open and include the leading dot and space: this keeps the helper functions, timer, and calculated amounts available for later steps.

```powershell
. ./workshop/run/stage2/00-connect.ps1 -ResourceGroup rg-ai-mock-source-msft-lab
. ./workshop/run/stage2/01-take-ticket.ps1
. ./workshop/run/stage2/02-check-order.ps1
. ./workshop/run/stage2/03-read-invoice.ps1
. ./workshop/run/stage2/04-check-price.ps1
. ./workshop/run/stage2/05-read-terms.ps1
. ./workshop/run/stage2/06-review.ps1
. ./workshop/run/stage2/07-draft-email.ps1
. ./workshop/run/stage2/08-record.ps1
. ./workshop/run/stage2/09-inspect-bank-request.ps1
```

Continue in the order above. If step 8 resolved the ticket but failed to update the tracker, rerun step 8 rather than taking the ticket again. For the evidence to look for and expected results, see the [manual Stage 2 guide](../2-work-it-by-hand.md).
