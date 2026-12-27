# Call the hosted agent: check its connections, or have it draft an outcome for each ticket.
#
#   ./build/deploy/invoke-hosted-agent.ps1 -HostAccount $HOSTED -Check
#   ./build/deploy/invoke-hosted-agent.ps1 -HostAccount $HOSTED EX-4568
param(
  [Parameter(Mandatory)][string]$HostAccount,
  [switch]$Check,
  [Parameter(ValueFromRemainingArguments)][string[]]$Tickets
)
$ErrorActionPreference = 'Stop'
if (-not $Check -and -not $Tickets) { throw 'Name a ticket, or use -Check.' }

$token = az account get-access-token --resource https://ai.azure.com --query accessToken --output tsv
if (-not $token) { throw 'Sign in with az login first.' }
$body = $Check ? @{ check = $true } : @{ tickets = @($Tickets) }
$url = "https://$HostAccount.services.ai.azure.com/api/projects/agent-host/agents/exceptions-agent/endpoint/protocols/invocations"
(Invoke-RestMethod "$url`?api-version=v1" -Method Post -Authentication Bearer -Token (ConvertTo-SecureString $token -AsPlainText) `
  -ContentType 'application/json' -Body ($body | ConvertTo-Json)).results
