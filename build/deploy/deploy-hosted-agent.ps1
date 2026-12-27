# Deploy the agent to a Foundry resource, wait until it is ready, and give its identity access.
# The same for Foundry's compute (option B) and your own cluster (option C). Load settings.ps1 first.
# Run it again to deploy a new version.
# The parameter can't be called Foundry: PowerShell ignores case, so it would hide $FOUNDRY from grant-access.ps1.
param([Parameter(Mandatory)][string]$HostAccount)
$ErrorActionPreference = 'Stop'

$agent = "https://$HostAccount.services.ai.azure.com/api/projects/agent-host/agents/exceptions-agent"
$token = az account get-access-token --resource https://ai.azure.com --query accessToken --output tsv
if (-not $token) { throw 'Sign in with az login first.' }
$auth = @{ Authentication = 'Bearer'; Token = (ConvertTo-SecureString $token -AsPlainText) }

$version = Invoke-RestMethod "$agent/versions?api-version=v1" -Method Post @auth -ContentType 'application/json' -Body (@{
    definition = @{
      kind                    = 'hosted'
      container_configuration = @{ image = $IMAGE }
      cpu                     = '1'
      memory                  = '2Gi'
      protocol_versions       = @(@{ protocol = 'invocations'; version = '2.0.0' })
      environment_variables   = $AGENT_SETTINGS
    }
  } | ConvertTo-Json -Depth 5)
"Created version $($version.version)"

foreach ($attempt in 1..60) {
  $version = Invoke-RestMethod "$agent/versions/$($version.version)?api-version=v1" @auth
  if ($version.status -notin 'creating', $null) { break }
  Start-Sleep 10
}
if ($version.status -ne 'active') { throw "The agent is $($version.status): $($version.error | ConvertTo-Json -Compress)" }

$identity = (Invoke-RestMethod "$agent`?api-version=v1" @auth).instance_identity
"Ready. Its identity is $($identity.principal_id)"
& "$PSScriptRoot/grant-access.ps1" -PrincipalId $identity.principal_id -ClientId $identity.client_id
