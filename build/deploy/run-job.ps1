# Run one command in the Container Apps job, wait for it and show its log. Load settings.ps1 first.
#
#   ./build/deploy/run-job.ps1 check
#   ./build/deploy/run-job.ps1 run EX-4568
param([Parameter(Mandatory, ValueFromRemainingArguments)][string[]]$AgentCommand)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

$job = @('--name', 'exceptions-agent', '--resource-group', $PLATFORM)
az containerapp job update @job --set-env-vars "AGENT_COMMAND=$AgentCommand" --output none
$execution = az containerapp job start @job --query name --output tsv
"Started $execution"
do {
  Start-Sleep 10
  $status = az containerapp job execution show @job --job-execution-name $execution --query properties.status --output tsv
} while ($status -in 'Running', 'Processing', 'Unknown')
az containerapp job logs show @job --execution $execution --container agent --format text --tail 50
"The job $($status.ToLower())"
