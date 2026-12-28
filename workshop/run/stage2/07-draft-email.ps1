$vendor = Erp "SELECT name, email FROM dbo.vendors WHERE vendor_id = 'V-003'"
if (!$vendor.email -or !$pay -or !$variance) { throw 'Vendor address or calculated amounts missing.' }
@"
To: $($vendor.email)
Subject: Invoice INV-003-11120: credit note request

Invoice INV-003-11120 on PO-7560 bills item 4421 at USD 208.95 per case.
The signed contract price is USD $contract. Under clause 3 we will pay USD $pay.
Please issue a credit note for USD $variance.

Northwind Traders, Accounts Payable
"@ | Set-Content "$WorkDir/EX-4568-email.txt"
Get-Content "$WorkDir/EX-4568-email.txt"
