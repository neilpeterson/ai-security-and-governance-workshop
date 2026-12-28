$case = Ticket 'EX-4568'
$case | Format-List ticket_id, status, subject, description
if ($case.status -notin 'open', 'in_progress') { throw "Cannot take ticket in status $($case.status)." }
$started = Get-Date
if ($case.status -eq 'open') { Ticket 'EX-4568/status' Put @{status='in_progress'} }
