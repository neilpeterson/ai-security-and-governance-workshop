#Requires -Version 7
param(
    [Parameter(Mandatory)][string]$ResourceGroup,
    [string]$Subscription,
    [string]$WorkDir = "$HOME/northwind-work"
)
$ErrorActionPreference = 'Stop'
$python = (Resolve-Path "$PSScriptRoot/../../../seed-data/.venv/bin/python").Path
$queryScript = "$PSScriptRoot/query.py"
$azScope = if ($Subscription) { @('--subscription', $Subscription) } else { @() }
$json = az deployment group show @azScope -g $ResourceGroup -n northwind-estate --query properties.outputs -o json
if ($LASTEXITCODE -ne 0) { throw 'Cannot read the Northwind deployment.' }
$outputs = $json | ConvertFrom-Json
$api = $outputs.apiUrl.value
if (!$api -or !$outputs.filesEndpoint.value -or !$outputs.sqlServer.value) { throw 'Missing Northwind deployment outputs.' }
$storage = ([uri]$outputs.filesEndpoint.value).Host.Split('.')[0]
$env:SQL_SERVER = $outputs.sqlServer.value
$env:SQL_DATABASE = $outputs.sqlDatabase.value
$null = New-Item -ItemType Directory -Force $WorkDir

function Ticket($path, $method = 'Get', $fields) {
    $options = @{ Uri = "$api/tickets/$path"; Method = $method }
    if ($fields) {
        $options.Body = $fields | ConvertTo-Json
        $options.ContentType = 'application/json'
    }
    Invoke-RestMethod @options
}
function Erp($query) {
    $result = & $python $queryScript $query
    if ($LASTEXITCODE -ne 0) { throw 'ERP query failed.' }
    $result | ConvertFrom-Json
}
function Fetch($path) {
    $dest = Join-Path $WorkDir (Split-Path $path -Leaf)
    az storage file download @azScope --account-name $storage --share-name ap-share --path $path --dest $dest --auth-mode login --enable-file-backup-request-intent -o none
    if ($LASTEXITCODE -ne 0) { throw "Download failed: $path" }
}
if ((Invoke-RestMethod "$api/healthz").status -ne 'ok') { throw 'Ticket API is not healthy.' }
Write-Host "Connected to $api; open tickets: $((Invoke-RestMethod "$api/tickets?status=open&limit=1").total)"
