$case = Ticket 'EX-4568'
if ($case.status -eq 'pending_approval') {
    if (!($case.comments | Where-Object { $_.author -eq 'b.chen' -and $_.body -eq 'Approved.' })) { throw 'Second-clerk approval is missing.' }
    if (($variance * 100) -ne 132220) { throw 'Complete step 04 first.' }
    if ((Read-Host 'Type RESOLVE to finalize EX-4568') -cne 'RESOLVE') { throw 'Not resolved.' }
    $case = Ticket 'EX-4568/status' Put @{
        status='resolved'; cause='price'; resolution='short_pay'; variance_usd=$variance
        resolution_reason='Price exceeds contract and tolerance; pay at contract price.'
        recommended_by='a.rivera'; approved_by='b.chen'
    }
}
if ($case.status -ne 'resolved' -or $case.resolution -ne 'short_pay') { throw 'Expected a resolved short-payment ticket.' }
Fetch 'exceptions_tracker.xlsx'
$minutes = if ($started) { [math]::Ceiling(((Get-Date) - $started).TotalMinutes) } else { [int](Read-Host 'Minutes spent on this case') }
& $python "$PSScriptRoot/update_tracker.py" "$WorkDir/exceptions_tracker.xlsx" $minutes
if ($LASTEXITCODE -ne 0) { throw 'Tracker edit failed.' }
az storage file upload @azScope --account-name $storage --share-name ap-share --path exceptions_tracker.xlsx --source "$WorkDir/exceptions_tracker.xlsx" --auth-mode login --enable-file-backup-request-intent -o none
if ($LASTEXITCODE -ne 0) { throw 'Tracker upload failed. Retry step 08.' }
