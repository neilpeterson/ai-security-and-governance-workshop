# Run 1: Deploy the Azure infrastructure

Put Northwind's systems in your Azure subscription and load their data, along with the services the agent needs. Every later stage uses them.

Commands are for PowerShell 7 on macOS.

| Northwind's system | Runs on |
|--------------------|---------|
| Ticketing: 180 open and 420 resolved exceptions | REST API on App Service |
| ERP: vendors, purchase orders, receipts, invoices | Azure SQL |
| File share: contracts, emails, invoices, policy manual, tracker | Azure Files |

| The agent, from stage 3 on | Runs on |
|----------------------------|---------|
| Models and invoice reader | A Foundry resource and project, with `gpt-5.2` and `text-embedding-3-large` |
| Contract search | Azure AI Search |
| Private network and audit logs | A virtual network with private endpoints, and Log Analytics |

Stage 2 doesn't need the agent's services. To leave them out for now, see [Agent options](#agent-options).

## 1. Install the tools

You need [Homebrew](https://brew.sh) and an Azure subscription where you can create resources and role assignments.

```powershell
brew install azure-cli python@3.13
brew tap microsoft/mssql-release https://github.com/Microsoft/homebrew-mssql-release
$env:HOMEBREW_ACCEPT_EULA = 'Y'
brew install msodbcsql18
```

`msodbcsql18` is the driver that loads the data. If Homebrew won't load it from an untrusted tap, run `brew trust --formula microsoft/mssql-release/msodbcsql18` and install it again.

`make` comes with Apple's command line tools. If `make --version` fails, run `xcode-select --install`.

## 2. Sign in

```powershell
az login
az account show --query name --output tsv
```

If that isn't the subscription you want, run `az account set --subscription '<name>'`.

## 3. Deploy

From the root of the repo:

```powershell
make build
```

It finds your public IP address, creates the `rg-ai-mock-source-msft-lab` resource group in West US 3, creates the agent's services in Sweden Central, loads the data, deploys the ticket API and installs the agent's Python packages. It ends with the API's address.

To use another group or region, run `make build RG=<name> LOCATION=<region>`. Then:

- Use the same values every time you run `make build` or `make reset`. Without them, `make` deploys a second copy to the default group. To set them once for a terminal, run `$env:RG = '<name>'` and `$env:LOCATION = '<region>'`, which `make` reads.
- Use the same group name wherever these guides say `rg-ai-mock-source-msft-lab`, and for `$ESTATE` in `build/deploy/settings.ps1` before stage 4.

If your subscription has no B1 quota, use a region that admits both new Basic SQL databases and your chosen Linux App Service plan. For example, `make build RG=<name> LOCATION=westus3 APP_SERVICE_SKU=P0v3` uses a more expensive Premium plan. If an earlier attempt left a plan and identity in the same group but in another region, add `REGIONAL_NAME_SUFFIX=-westus3` to avoid a name collision. Reuse these settings on later builds and resets too; changing regions does not delete the old resources.

### Agent options

Add these to `make build`, and use the same ones on later builds and resets:

| Option | What it does |
|--------|--------------|
| `AI=false` | Leaves out Foundry, the models, search and their network. Run `make build` without it when you reach stage 3. It doesn't delete services you already have |
| `AI_LOCATION=<region>` | Puts the agent's services in another region. It needs Content Understanding, both models and Azure AI Search. Choose before the first build |
| `MODEL_CAPACITY=<number>` | Thousands of tokens a minute for each model. The default is 50. Lower it if your quota is too small |
| `AI_PUBLIC_ACCESS=Disabled` | Closes the public address of Foundry and search. Your Mac can then reach them only through a VPN into `vnet-agent`, which this repo doesn't create, so stage 3 won't run |

**If a model, Foundry or search fails to deploy,** the whole command stops before it loads any data. Run it again with `AI=false` to carry on with stage 2 while you sort out the quota or policy.

## 4. Check it

```powershell
$RG = 'rg-ai-mock-source-msft-lab'
$API = az deployment group show --resource-group $RG --name northwind-estate --query properties.outputs.apiUrl.value --output tsv
Invoke-RestMethod "$API/healthz"
(Invoke-RestMethod "$API/tickets?status=open").total
```

You should see `ok` and `180`. The first call can take a minute while the app starts.

## Good to know

- **Access:** only your IP address is let in, and the API has no sign-in of its own. If your address changes, run `make build` again, then remove the old address from the SQL firewall.
- **Foundry's settings:** no API keys, outbound access restricted, a firewall that blocks every address but yours, a private endpoint, and 90 days of audit logs. If your organization's policy bans public access altogether, the build is refused: use `AI_PUBLIC_ACCESS=Disabled`.
- **Content filter:** the build creates a stricter filter called `default-rai-policy` but doesn't apply it, so the models use Foundry's default.
- **Running `make build` again** keeps the SQL data but uploads the files again, so rows you added to the tracker are lost.
- **Reset the data:** `make reset` undoes every ticket change and deletes the agent's drafts.
- **Cost:** App Service, SQL, the search service and the private endpoints are billed even when idle. The models are billed only when used.

## Delete it

If you did stage 4, [clean that up](4-deploy-the-agent.md#clean-up) first, because it uses this group's network. This removes the whole resource group, including the agent's services, and can't be undone:

```powershell
$FOUNDRY = az deployment group show --resource-group $RG --name northwind-estate --query properties.outputs.foundryName.value --output tsv
$AI_LOCATION = az deployment group show --resource-group $RG --name northwind-estate --query properties.outputs.aiLocation.value --output tsv
az group delete --name $RG
az cognitiveservices account purge --name $FOUNDRY --resource-group $RG --location $AI_LOCATION
```

The last command frees the Foundry name. Without it, the next `make build` in a group with the same name fails, because Azure keeps a deleted Foundry resource for 48 hours.

Next: [2. Work the process by hand](2-work-it-by-hand.md)
