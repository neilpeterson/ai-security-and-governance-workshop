# Run 4: Deploy the agent to Azure and test it there

Move the agent off your Mac. The code is the same as in stage 3, in a container. You choose where the container runs, and can try all three hosts side by side.

Commands are for PowerShell 7 on macOS, from the root of the repo.

> **Not yet run against Azure.** The commands were checked as far as they can be without a subscription. Step 5 on each host tests every connection first, so a gap shows up there and not halfway through a ticket.

## How it fits together

| Part | Where it runs |
|------|---------------|
| Drafting: read the ticket, investigate, draft an outcome | Azure, as the agent's own identity |
| Approving, then recording the outcome | Your Mac, as you |
| Drafts, between the two | A storage container called `agent-state` |
| Models, contract search, invoice reader | The services from stage 1 |

**The agent can draft but can't approve.** Foundry doesn't tell the code who is calling, so a name in a request would prove nothing. Your name comes from `az login`, as in stage 3. The agent's identity can only read the ERP's `agent` views and the `ap-share` files, so it can't touch the tracker or the bank accounts. The ticket API still has no sign-in, so nothing but the code stops the agent resolving a ticket.

**The agent reaches Northwind through a private network.** Northwind's firewalls admit only known addresses, and a hosted agent has none, so each system gets a private endpoint. The network itself comes from `make build`, which already put Foundry and contract search on it.

## Choose a host

| | [A. Container Apps](4a-container-apps.md) | [B. Foundry hosted](4b-foundry-hosted.md) | [C. Foundry hosted on AKS](4c-foundry-hosted-on-aks.md) |
|---|---|---|---|
| Where it runs | A job in your network | Foundry's compute, joined to your network | Your own Kubernetes cluster, managed through Foundry |
| How you start it | Start the job | Call the agent's endpoint | Call the agent's endpoint |
| Identity | A managed identity | Its own Entra agent identity | Its own Entra agent identity |
| Versions and sessions | You manage images | Foundry | Foundry |
| You look after | The job | Nothing that runs | The cluster, its nodes and upgrades |
| Paid for when idle | No compute | No compute | Two virtual machines |
| Status | Generally available | Generally available | Public preview |
| Fits | The simplest way to run it | Governing the agent as an agent | Rules that keep workloads in your own cluster |

Start with A to prove that the network and permissions work, because it has the fewest parts. Then try B, which is the best fit for the governance work in part 3. Try C last: it is new, costs the most and takes the longest to set up.

B and C each need a small Foundry resource of their own, because Foundry accepts a [network](https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks) or a [cluster](https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agent-own-aks-faq) only when the resource is created. The models stay where they are. B's resource follows the same rules as the one with the models. C's doesn't yet: see its [notes](4c-foundry-hosted-on-aks.md#good-to-know).

## 1. Get ready

You need [stage 3](3-run-the-agent-locally.md) finished, with everything still deployed. Then put the tickets back as they were. This also updates the ticket API so that it stays reachable from your Mac once it has a private endpoint:

```powershell
make reset
```

Create a resource group for this stage, and register the Azure services it uses. You do this once. If you set `AI_LOCATION` in stage 1, use that region here:

```powershell
az group create --name rg-agent-platform --location swedencentral --output none
foreach ($service in 'App', 'ContainerRegistry', 'Network', 'OperationalInsights', 'Storage') {
  az provider register --namespace "Microsoft.$service" --wait
}
```

## 2. Load the settings

Run this now, and again in every new terminal. It creates nothing:

```powershell
. ./build/deploy/settings.ps1
"$REGISTRY  $STATE_STORAGE  $FOUNDRY"
```

You should see three names that end in the same eight characters. This also points your terminal at the shared drafts, so use a new terminal if you go back to stage 3.

## 3. Create the shared parts

The private endpoints for Northwind's systems, an image registry and storage for drafts:

```powershell
$IP = Invoke-RestMethod https://api.ipify.org
az deployment group create --resource-group $PLATFORM --name agent-shared --output none `
  --template-file build/deploy/shared.bicep `
  --parameters clientIp=$IP adminObjectId=$ME suffix=$SUFFIX location=$LOCATION estateGroup=$ESTATE estateStorageName=$ESTATE_STORAGE `
    ticketApiName=$TICKET_API_NAME sqlServerName=$($SQL_SERVER.Split('.')[0])
```

**Check** that you can still reach the ticket API from your Mac:

```powershell
Invoke-RestMethod "$TICKET_API/healthz"
```

## 4. Build the image

Azure builds it, so you don't need Docker:

```powershell
az acr build --registry $REGISTRY --image exceptions-agent:v1 --platform linux/amd64 build/workflow
```

If you change the code later, use a new tag here and in `$IMAGE` in [settings.ps1](../../build/deploy/settings.ps1), then deploy the host again.

## 5. Deploy to a host and draft

Follow one of these, then come back:

- [A. Container Apps](4a-container-apps.md)
- [B. Foundry hosted](4b-foundry-hosted.md)
- [C. Foundry hosted on AKS](4c-foundry-hosted-on-aks.md)

Each one ends with a draft for EX-4568 waiting for approval.

## 6. Approve from your Mac

This is the same on every host:

```powershell
Push-Location build/workflow
.venv/bin/python -m exceptions_workflow pending
.venv/bin/python -m exceptions_workflow show EX-4568
.venv/bin/python -m exceptions_workflow approve EX-4568
Pop-Location
```

The draft should recommend `short_pay` with a credit note of USD 1,322.20, as in stages 2 and 3. **Check what was recorded:**

```powershell
Invoke-RestMethod "$TICKET_API/tickets/EX-4568" | Format-List status, resolution, variance_usd, recommended_by, approved_by
```

Then draft EX-4542, EX-4524 and EX-4447 on the host. They should end [as they did on your Mac](3-run-the-agent-locally.md#4-try-the-cases-it-should-stop).

## Try another host

A ticket runs only once, whichever host runs it. To use the same tickets on the next host, put Northwind's data back and delete the drafts:

```powershell
make reset
az storage blob delete-batch --account-name $STATE_STORAGE --source agent-state --auth-mode login
```

## Clean up

Delete the hosts first, with the commands at the end of each host's guide. Then this deletes the shared parts, and can't be undone:

```powershell
az group delete --name $PLATFORM
```

The models, search and Northwind's systems stay. [Stage 1](1-deploy-azure.md#delete-it) deletes those.

## If something fails

| You see | Do this |
|---------|---------|
| `Northwind's systems weren't found` | Run `az login`, and check that stage 1 is deployed |
| `Foundry was not found` | Stage 1 was deployed with `AI=false`. Run `make build` without it |
| One line of the check says `FAILED` with 401 or 403 | Roles can take 10 minutes to work. Wait, then check again |
| `ERP database: FAILED` with a timeout or "server not found" | The host can't reach the private endpoint. Confirm that `pe-sql` in `rg-agent-platform` is approved |
| `ERP database: FAILED` with "login failed" | Run the host's grant step again |
| `show` or `pending` is refused | Your IP address changed. Run `make build` and step 3 again |
| `is already resolved`, or a run that does nothing | That ticket has been used. See [Try another host](#try-another-host) |
