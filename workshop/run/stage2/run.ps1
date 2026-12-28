#Requires -Version 7
param(
    [Parameter(Mandatory)][string]$ResourceGroup,
    [string]$Subscription,
    [string]$WorkDir = "$HOME/northwind-work"
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/00-connect.ps1" -ResourceGroup $ResourceGroup -Subscription $Subscription -WorkDir $WorkDir
foreach ($step in (Get-ChildItem "$PSScriptRoot/0[1-9]-*.ps1" | Sort-Object Name)) {
    Write-Host "`n$($step.BaseName)"
    if ((Read-Host 'Press Enter to continue, or type stop') -ne '') { return }
    . $step.FullName
}
