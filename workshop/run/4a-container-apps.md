# Run 4A: Host the agent on Container Apps

The agent runs as a job: it starts, drafts, saves the draft and stops. Do steps 1 to 4 of [guide 4](4-deploy-the-agent.md) first, and stay in the same terminal.

## 1. Deploy the job

```powershell
$settings = ConvertTo-Json -Compress @($AGENT_SETTINGS.GetEnumerator() | ForEach-Object { @{ name = $_.Key; value = $_.Value } })
az deployment group create --resource-group $PLATFORM --name agent-container-apps --output none `
  --template-file build/deploy/container-apps.bicep `
  --parameters image=$IMAGE registryName=$REGISTRY estateGroup=$ESTATE location=$LOCATION "settings=$settings"
```

This creates the job, its managed identity, and a log workspace.

## 2. Give it access

```powershell
$identity = az deployment group show --resource-group $PLATFORM --name agent-container-apps --query properties.outputs | ConvertFrom-Json
./build/deploy/grant-access.ps1 -PrincipalId $identity.principalId.value -ClientId $identity.clientId.value
```

It lists five grants: files, drafts, contract search, models and the ERP's `agent` views.

## 3. Check the connections

The logs need an extension to the Azure CLI:

```powershell
az extension add --name containerapp --upgrade
./build/deploy/run-job.ps1 check
```

You should see `ok` for all seven services. If one failed, use the [table in guide 4](4-deploy-the-agent.md#if-something-fails). New roles can take 10 minutes.

## 4. Draft

```powershell
./build/deploy/run-job.ps1 run EX-4568
```

The log should end with `EX-4568: awaiting_approval short_pay, needs ap_clerk`. If the log is empty, Azure has already removed the container. The draft is still saved, so carry on.

Now [approve it from your Mac](4-deploy-the-agent.md#6-approve-from-your-mac).

To run it without you, change the trigger in [container-apps.bicep](../../build/deploy/container-apps.bicep) to a schedule and `AGENT_COMMAND` to `run --next 5`.

## Delete it

```powershell
az containerapp job delete --name exceptions-agent --resource-group $PLATFORM --yes
az containerapp env delete --name cae-agent --resource-group $PLATFORM --yes
az identity delete --name id-agent-container-apps --resource-group $PLATFORM
az monitor log-analytics workspace delete --workspace-name log-agent --resource-group $PLATFORM --yes
```
