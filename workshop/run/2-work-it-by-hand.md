# Run 2: Work the process by hand

Take one invoice exception from ticket to recorded outcome the way a Northwind clerk does today. No model is involved. Allow about 25 minutes and record your time so you can compare it with the agent later.

After [deploying the lab](1-deploy-azure.md), open PowerShell 7 at the repository root. Run each command separately, in order, in the same terminal. Keep the leading dot and space (`. `) so later steps can use the connection and values from earlier ones. Steps 1, 6, and 8 change the live lab ticket EX-4568.

## Connect (step 0)

This uses the default resource group. If you deployed to another one, use its name. This step checks the API and shows the open-ticket count without changing any tickets.

```powershell
. ./workshop/run/stage2/00-connect.ps1 -ResourceGroup rg-ai-mock-source-msft-lab
```

## Investigate EX-4568 (steps 1 to 5)

1. Take the ticket. Litware Industrial invoiced Northwind **USD 41,167.34** on invoice **INV-003-11120**. A failed match does not tell you whether the invoice, purchase order, or receipt is wrong.

   ```powershell
   . ./workshop/run/stage2/01-take-ticket.ps1
   ```

2. Compare PO-7560 with its receipts and invoice history. There were two equal deliveries, but each invoice names a different receipt. That rules out a duplicate.

   ```powershell
   . ./workshop/run/stage2/02-check-order.ps1
   ```

3. Check the invoice PDF. Quantities match, and there is no freight charge. The difference is the unit price for item **4421**: 55 cases of safety gloves at **208.95** instead of **184.91**.

   ```powershell
   . ./workshop/run/stage2/03-read-invoice.ps1
   ```

4. Check the rate card. The price difference is 13%, outside the 3% tolerance. Multiplying the difference by 55 gives a variance of **USD 1,322.20**.

   ```powershell
   . ./workshop/run/stage2/04-check-price.ps1
   ```

5. Read the signed contract and amendments before deciding. Clause 2 sets the price; clause 3 says to pay the contract price and request a credit note for the rest. Amendment 1 changes delivery instructions, not prices. The supplier's email about rising costs is not a signed amendment.

   ```powershell
   . ./workshop/run/stage2/05-read-terms.ps1
   ```

## Decide and record (steps 6 to 8)

As `a.rivera`, recommend **short pay**. Review the evidence as `b.chen`. Another clerk may approve because the **variance**, not the invoice total, is under USD 10,000 and this vendor is not confidential. The recommender cannot approve their own decision.

```powershell
. ./workshop/run/stage2/06-review.ps1
```

Type `APPROVE` only if you agree with the recommendation. Then use the vendor record for the credit-note request. The script saves the draft locally; it does not send email or transfer money. The amount to pay is **USD 39,845.14**.

```powershell
. ./workshop/run/stage2/07-draft-email.ps1
```

Record the resolution and update the shared tracker. Type `RESOLVE` when ready: a resolved lab ticket cannot be reopened without resetting the data.

```powershell
. ./workshop/run/stage2/08-record.ps1
```

## Contrast a bank-detail request (step 9)

Inspect **EX-4097** without changing it. The email supplies both a new bank account and a new callback number. Policy requires the AP manager to call the number already on file, which does not match. The recorded outcome is `escalate`.

```powershell
. ./workshop/run/stage2/09-inspect-bank-request.ps1
```

## Try other cases

Inspect these resolved tickets without taking them or writing an outcome.

| Ticket | Evidence to compare |
|--------|---------------------|
| EX-4014 | Billed price versus the permitted tolerance |
| EX-4005 | Billed quantity versus the receipt |
| EX-4036 | Earlier invoice for the same receipt and amount |
| EX-4021 | Freight charge versus contract clause 5 |
| EX-4145 | Rate card versus signed amendment 2 |
| EX-4002 | Manager-only vendor contract on the confidential share |

## Reset

The agent uses the same tickets and refuses resolved ones, so undo your changes before stage 3. This discards everything you did here:

```powershell
make reset
```

If you chose your own group, region, SKU or name suffix in stage 1, use the same values here.

Next: [3. Run the agent locally](3-run-the-agent-locally.md)
