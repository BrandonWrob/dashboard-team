# Finding what's in Azure

## Before you start

- The Azure CLI (`az`) must be installed and signed in. Check with `az account show`.
  - If it isn't installed, give the user the install page: https://learn.microsoft.com/cli/azure/install-azure-cli
  - If it isn't signed in, ask the user to run `az login` themselves. Never handle their password.
- Every command on this page is **read-only**. Running them is fine once the user has said you may look.
- Never run a command that creates, changes or deletes anything without the user's yes (see SKILL.md step 6).
- Use `-o table` for people and `-o json` when you need to read the fields.
- If tools from Microsoft's Azure MCP server or `azure` plugin are available in the session, you can use them for the same lookups.

## Where am I?

```
az account show -o table                      # current subscription and tenant
az account list -o table                      # every subscription you can see
az account set --subscription "<name or id>"  # switch (read-only in effect, but tell the user)
az group list -o table                        # resource groups
```

## What's there?

```
az resource list -g <group> -o table                                 # everything in a group
az resource list --query "[?type=='Microsoft.Web/sites'].{name:name, group:resourceGroup}" -o table
az appservice plan list --query "[].{name:name, sku:sku.name, apps:numberOfSites, group:resourceGroup}" -o table
az webapp list --query "[].{name:name, plan:appServicePlanId, state:state}" -o table
az staticwebapp list -o table
az functionapp list -o table
az containerapp list -o table                  # needs the containerapp extension (az prompts to add it)
az vm list -d --query "[].{name:name, size:hardwareProfile.vmSize, power:powerState}" -o table
az sql server list -o table && az sql db list -g <group> -s <server> -o table
az storage account list --query "[].{name:name, sku:sku.name, group:resourceGroup}" -o table
az keyvault list -o table
az cognitiveservices account list -o table     # Azure OpenAI and other AI resources
```

To search across every subscription, use Resource Graph. It needs the `resource-graph` extension, which az offers to install:

```
az graph query -q "Resources | summarize count() by type | order by count_ desc" -o table
az graph query -q "Resources | where type =~ 'microsoft.web/serverfarms' | project name, resourceGroup, sku.name, properties.numberOfSites" -o table
```

## Questions IT people get

| Question | How to answer |
|---|---|
| Is there an App Service plan with room for one more small app? | Run `az appservice plan list` and look at `numberOfSites` and the SKU. A B1 or larger plan running 1–3 small apps usually has room. Confirm with the plan's CPU and memory in the portal under Metrics |
| Do we already have Azure OpenAI? | Run `az cognitiveservices account list --query "[?kind=='OpenAI' \|\| kind=='AIServices']"`, then `az cognitiveservices account deployment list -g <group> -n <name> -o table` for its models |
| Which regions can I use? | Run `az account list-locations -o table`. Also check ORG-STANDARDS.md, which may limit the regions |
| Is this GPU available here, and do we have quota? | See gpu.md, step 5 |
| What is this costing? | See costs.md, "Actual spend" |
| What's idle or oversized? | `az advisor recommendation list --category Cost -o table` |

## Without the CLI (portal)

| To find | Go to |
|---|---|
| Everything | **All resources**, filtered by type or resource group |
| Spend | **Cost Management + Billing**, then **Cost analysis** |
| Idle or oversized resources | **Advisor**, then **Cost** |
| Quotas | **Quotas**, then **Compute** |

## Learning about a service

- Microsoft Learn is the source for current limits and features: https://learn.microsoft.com/azure/
- The Azure Architecture Center's compute decision tree: https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-decision-tree
- The pricing calculator, for an estimate IT can open and adjust: https://azure.microsoft.com/pricing/calculator/
