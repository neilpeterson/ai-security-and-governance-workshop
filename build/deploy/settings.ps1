# Names and settings that guide 4 uses. Load it with a dot, from the root of the repo:
#
#   . ./build/deploy/settings.ps1
#
# It creates nothing.

$ESTATE = 'rg-ai-mock-source-msft-lab'
$PLATFORM = 'rg-agent-platform'

function output($name) {
  az deployment group show --resource-group $ESTATE --name northwind-estate --query "properties.outputs.$name.value" --output tsv
}
$SQL_SERVER = output sqlServer
$SQL_DATABASE = output sqlDatabase
$FILES_ENDPOINT = output filesEndpoint
$TICKET_API = output apiUrl
$TICKET_API_NAME = output apiName
if (-not ($SQL_SERVER -and $FILES_ENDPOINT -and $TICKET_API)) { throw "Northwind's systems weren't found. Do guide 1 first." }

# The agent's services, from the same deployment.
$LOCATION = output aiLocation
$FOUNDRY = output foundryName                # holds the models and the invoice reader
$SEARCH = output searchName
$LOGS = output logsId
if (-not $FOUNDRY) { throw 'Foundry was not found. Run make build without AI=false.' }

$ESTATE_STORAGE = ([uri]$FILES_ENDPOINT).Host.Split('.')[0]
$SUFFIX = $ESTATE_STORAGE.Substring(4)
$HOSTED = "foundry-hosted-$SUFFIX"           # runs the agent, option B
$HOSTED_AKS = "foundry-aks-$SUFFIX"          # runs the agent, option C
$REGISTRY = "acragent$SUFFIX"
$STATE_STORAGE = "stagent$SUFFIX"
$IMAGE = "$REGISTRY.azurecr.io/exceptions-agent:v1"
$ME = az ad signed-in-user show --query id --output tsv
$SUBSCRIPTION = az account show --query id --output tsv

# What the agent needs to know, wherever it runs.
$AGENT_SETTINGS = [ordered]@{
  SQL_SERVER                     = $SQL_SERVER
  SQL_DATABASE                   = $SQL_DATABASE
  FILES_ENDPOINT                 = $FILES_ENDPOINT
  TICKET_API                     = $TICKET_API
  MODEL_PROJECT_ENDPOINT         = output projectEndpoint
  FOUNDRY_MODEL                  = output modelName
  CONTENT_UNDERSTANDING_ENDPOINT = output foundryEndpoint
  SEARCH_ENDPOINT                = output searchEndpoint
  SEARCH_INDEX                   = 'contracts'
  SEARCH_SEMANTIC_CONFIGURATION  = 'clauses'
  WORKFLOW_STATE_URL             = "https://$STATE_STORAGE.blob.core.windows.net/agent-state"
}

# The same settings for this terminal, so that you can read and approve the hosted agent's drafts.
foreach ($name in $AGENT_SETTINGS.Keys) { Set-Item "env:$name" $AGENT_SETTINGS[$name] }
$env:FOUNDRY_PROJECT_ENDPOINT = $env:MODEL_PROJECT_ENDPOINT
$env:PEOPLE_FILE = "$HOME/northwind-people.json"
