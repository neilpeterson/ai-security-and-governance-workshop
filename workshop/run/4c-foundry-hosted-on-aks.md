# Run 4C: Host the agent in Foundry, on your own AKS cluster

You deploy and call the agent through Foundry, exactly as in [4B](4b-foundry-hosted.md), but its container runs on your Kubernetes cluster. Each session gets its own small virtual machine (Kata) on a node pool kept for agents.

This is a [public preview](https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agent-own-aks). The cluster has two virtual machines with 12 vCPUs in total, billed until you delete them. Do steps 1 to 4 of [guide 4](4-deploy-the-agent.md) first, and stay in the same terminal.

## 1. Create the cluster

```powershell
foreach ($service in 'ContainerService', 'KubernetesConfiguration', 'ManagedIdentity') {
  az provider register --namespace "Microsoft.$service" --wait
}
$AKS = 'aks-agent'
$SUBNET = az network vnet subnet show --resource-group $ESTATE --vnet-name vnet-agent --name aks --query id --output tsv

az aks create --name $AKS --resource-group $PLATFORM --location $LOCATION --output none `
  --node-count 1 --node-vm-size Standard_D4ds_v5 --os-sku AzureLinux --no-ssh-key `
  --network-plugin azure --network-plugin-mode overlay --network-policy calico --vnet-subnet-id $SUBNET `
  --enable-oidc-issuer --enable-workload-identity --attach-acr $REGISTRY
```

The network settings, OIDC issuer and workload identity are [what Foundry requires](https://learn.microsoft.com/azure/foundry/agents/how-to/hosted-agent-own-aks-prerequisites). `--attach-acr` lets the cluster pull your image.

## 2. Add the node pool for agents

```powershell
az aks nodepool add --name sandbox --cluster-name $AKS --resource-group $PLATFORM --output none `
  --mode User --node-count 1 --node-vm-size Standard_D8as_v5 --vnet-subnet-id $SUBNET `
  --os-sku AzureLinux --workload-runtime KataVmIsolation --labels agents.ai.azure.com/sandbox-node=true
```

If Azure refuses either size for quota, ask for more in the portal under **Quotas**, or choose a smaller size. Microsoft's minimum is 1 vCPU and 4 GiB.

## 3. Connect Foundry to the cluster

The first command checks the cluster before it creates anything, and lists what is wrong if it doesn't qualify. It then creates the Foundry resource, two identities and storage for sessions:

```powershell
$AKS_ID = az aks show --name $AKS --resource-group $PLATFORM --query id --output tsv
az cognitiveservices account create --name $HOSTED_AKS --resource-group $PLATFORM --location $LOCATION `
  --kind AIServices --sku S0 --custom-domain $HOSTED_AKS --agent-hosting-cluster $AKS_ID --output none
az cognitiveservices account project create --name $HOSTED_AKS --resource-group $PLATFORM --location $LOCATION `
  --project-name agent-host --output none
```

You can't change or remove the cluster later without deleting this Foundry resource. Then give yourself the **Foundry User** role on it, and wait about 10 minutes:

```powershell
$HOSTED_AKS_ID = az cognitiveservices account show --name $HOSTED_AKS --resource-group $PLATFORM --query id --output tsv
az role assignment create --role 53ca6127-db72-4b80-b1b0-d745d6d5456d --scope $HOSTED_AKS_ID `
  --assignee-object-id $ME --assignee-principal-type User --output none
```

## 4. Deploy, check and draft

These are the scripts from 4B, pointed at this resource:

```powershell
./build/deploy/deploy-hosted-agent.ps1 -HostAccount $HOSTED_AKS
./build/deploy/invoke-hosted-agent.ps1 -HostAccount $HOSTED_AKS -Check
```

You should see `ok` for all seven services. New roles can take 10 minutes. Then:

```powershell
./build/deploy/invoke-hosted-agent.ps1 -HostAccount $HOSTED_AKS EX-4568
```

You should see `EX-4568: awaiting_approval short_pay, needs ap_clerk`. Now [approve it from your Mac](4-deploy-the-agent.md#6-approve-from-your-mac).

## 5. See it on your cluster

```powershell
az aks install-cli
az aks get-credentials --name $AKS --resource-group $PLATFORM
kubectl get pods --all-namespaces --output wide
```

Foundry's own parts are in `foundry-system`. The agent's pods are in a namespace for the project, on the `sandbox` nodes.

## Good to know

- **This Foundry resource doesn't follow the rules that the others do.** The command that connects a cluster has no options for the firewall, outbound limits or audit logs, and the preview's documentation doesn't say whether it works with them. If your organization enforces them, expect this step to be refused.
- **Foundry reaches the cluster over the public internet here,** signed in with Entra. A private route needs a network on the Foundry resource as well.
- **If creating the resource fails** with "not authorized to run commands on the configured AKS cluster", Microsoft's [announcement](https://devblogs.microsoft.com/foundry/hosted-agents-on-your-own-aks-public-preview/) says to give the hosting identity the **Azure Kubernetes Service Cluster Admin Role** and **Azure Kubernetes Service RBAC Cluster Admin**, then delete and purge the resource and try again.

## Delete it

Keep the cluster running until the Foundry resource is gone, because Foundry removes its own parts from it:

```powershell
az cognitiveservices account delete --name $HOSTED_AKS --resource-group $PLATFORM
az cognitiveservices account purge --name $HOSTED_AKS --resource-group $PLATFORM --location $LOCATION
az aks delete --name $AKS --resource-group $PLATFORM --yes
```

The identities and the storage account that step 3 made stay until you delete the `rg-agent-platform` group.
