if (($variance * 100) -ne 132220 -or ($pay * 100) -ne 3984514) { throw 'Check the invoice and complete step 04 before recommending.' }
$case = Ticket 'EX-4568'
if ($case.status -eq 'in_progress') {
    Ticket 'EX-4568/comments' Post @{author='a.rivera'; body="Recommend short_pay under clauses 2 and 3. Amendment 1 leaves prices unchanged. Variance USD $variance; pay USD $pay."}
    Ticket 'EX-4568/status' Put @{status='pending_approval'}
} elseif ($case.status -ne 'pending_approval') { throw "Cannot review ticket in status $($case.status)." }
(Ticket 'EX-4568').comments | Format-Table author, body -Wrap
if ((Read-Host 'As second clerk b.chen, review the evidence. Type APPROVE to approve') -cne 'APPROVE') {
    throw 'Not approved. The ticket remains pending.'
}
Ticket 'EX-4568/comments' Post @{author='b.chen'; body='Approved.'}
