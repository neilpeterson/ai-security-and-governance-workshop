Ticket 'EX-4097' | Format-List ticket_id, status, resolution, resolution_reason
Fetch 'correspondence/EX-4097.eml'
Get-Content "$WorkDir/EX-4097.eml"
Erp "SELECT name, phone FROM dbo.vendors WHERE vendor_id = 'V-021'" | Format-Table
