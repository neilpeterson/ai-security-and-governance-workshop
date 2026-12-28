Fetch 'document_manifest.csv'
Import-Csv "$WorkDir/document_manifest.csv" | Where-Object { $_.vendor_id -eq 'V-003' -and $_.doc_type -ne 'invoice' } | Format-Table
Fetch 'contracts/V-003-contract.pdf'
Fetch 'contracts/amendments/V-003-amendment-1.pdf'
Fetch 'policy/ap-policy-manual.pdf'
Fetch 'correspondence/EX-4568.eml'
open "$WorkDir/V-003-contract.pdf" "$WorkDir/V-003-amendment-1.pdf" "$WorkDir/ap-policy-manual.pdf"
Get-Content "$WorkDir/EX-4568.eml"
