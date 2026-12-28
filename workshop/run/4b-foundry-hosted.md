# Run 4B: Host the agent in Foundry

Foundry runs the container on its own compute, joined to your network. The agent gets an endpoint and its own Entra agent identity. Do steps 1 to 4 of [guide 4](4-deploy-the-agent.md) first, and stay in the same terminal.

## 1. Create the Foundry resource

This one only hosts the agent. It joins the network that `make build` created, and has no models. It can't share the resource that has them: Foundry accepts a network only when a resource is created, so you would have to delete the models' resource to change or remove it.

Like the first, it takes no API keys, admits only your IP address and keeps audit logs:

```powershell
$IP = Invoke-RestMethod https://api.ipify.org
az deployment group create --resource-group $PLATFORM --name agent-foundry-hosted --output none `
  --template-file build/deploy/foundry-hosted.bicep `
  --parameters name=$HOSTED registryName=$REGISTRY adminObjectId=$ME `
    clientIp=$IP estateGroup=$ESTATE logsId=$LOGS location=$LOCATION
```

It also gives you the **Foundry User** role on the resource, which you need even as the subscription's owner. Wait about 10 minutes for it to work.

## 2. Deploy the agent

```powershell
./build/deploy/deploy-hosted-agent.ps1 -HostAccount $HOSTED
```

This creates a version of the agent from your image, waits until it is active, then gives its new identity the same five grants as the other hosts. A 401 or 403 means that your role isn't working yet, or that your IP address changed. For a new address, run step 1 again.

## 3. Check the connections

```powershell
./build/deploy/invoke-hosted-agent.ps1 -HostAccount $HOSTED -Check
```

You should see `ok` for all seven services. New roles can take 10 minutes.

**Watch the ERP line.** It is the only connection that isn't HTTPS: SQL uses port 1433. Microsoft's documentation says that an agent [with an egress policy](https://learn.microsoft.com/azure/foundry/agents/how-to/troubleshoot-hosted-agent-egress) can use only ports 80 and 443. It doesn't say what applies without one, which is how this agent is deployed. If only that line times out, the port is the likely cause, and the ERP would need an HTTPS API in front of it.

## 4. Draft

```powershell
./build/deploy/invoke-hosted-agent.ps1 -HostAccount $HOSTED EX-4568
```

You should see `EX-4568: awaiting_approval short_pay, needs ap_clerk`. If the call times out, the agent may still have finished: look for the draft with `pending`.

Now [approve it from your Mac](4-deploy-the-agent.md#6-approve-from-your-mac).

To see the agent, open the `agent-host` project of `foundry-hosted-…` in the [Foundry portal](https://ai.azure.com). Its identity is what you govern in part 3.

## Delete it

The purge matters: until then, Foundry holds on to the network and you can't delete it.

```powershell
az cognitiveservices account delete --name $HOSTED --resource-group $PLATFORM
az cognitiveservices account purge --name $HOSTED --resource-group $PLATFORM --location $LOCATION
```
