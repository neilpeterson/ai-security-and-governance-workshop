# Give a hosted agent's identity what it needs to draft, and nothing that records an outcome.
# Safe to repeat. Load settings.ps1 first.
param(
  [Parameter(Mandatory)][string]$PrincipalId,
  [Parameter(Mandatory)][string]$ClientId
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

$resources = "/subscriptions/$SUBSCRIPTION/resourceGroups"
$grants = @(
  # Read ap-share, but not ap-confidential, and no write: the agent can't touch the tracker.
  @('Storage File Data Privileged Reader', "$resources/$ESTATE/providers/Microsoft.Storage/storageAccounts/$ESTATE_STORAGE/fileServices/default/fileshares/ap-share"),
  # Save drafts.
  @('Storage Blob Data Contributor', "$resources/$PLATFORM/providers/Microsoft.Storage/storageAccounts/$STATE_STORAGE/blobServices/default/containers/agent-state"),
  # Search the contracts, but not change the index.
  @('Search Index Data Reader', "$resources/$PLATFORM/providers/Microsoft.Search/searchServices/$SEARCH/indexes/contracts"),
  # Foundry User, by ID: call the model and the invoice reader.
  @('53ca6127-db72-4b80-b1b0-d745d6d5456d', "$resources/$PLATFORM/providers/Microsoft.CognitiveServices/accounts/$FOUNDRY")
)
foreach ($grant in $grants) {
  az role assignment create --role $grant[0] --scope $grant[1] `
    --assignee-object-id $PrincipalId --assignee-principal-type ServicePrincipal --output none
  "Granted $($grant[0]) on $($grant[1].Split('/')[-1])"
}

# SELECT on the agent views, and nothing in dbo, which holds the bank accounts.
$env:SQL_SERVER, $env:SQL_DATABASE = $SQL_SERVER, $SQL_DATABASE
& "$PSScriptRoot/../../seed-data/.venv/bin/python" "$PSScriptRoot/grant_sql.py" "agent-$ClientId" $ClientId
