# Estimating cost

## Get prices from the API

`scripts/azure_price.py` queries Azure's public Retail Prices API. No sign-in is needed.
- It returns pay-as-you-go list prices in USD.
- It leaves out free grants, enterprise agreement discounts and tax, so the org's real price may be lower.
- `--product`, `--sku` and `--meter` match when the text appears anywhere in the field, ignoring case.
- Spot and low-priority rows are hidden unless you pass `--spot`.

| What | Command (add `--region <armRegionName>`) |
|---|---|
| App Service plan (Linux) | `--service "Azure App Service" --product "Basic Plan - Linux"` (or `"Premium v3 Plan - Linux"`) |
| Static Web Apps Standard | `--product "Static Web Apps" --meter "Standard App"` (it's priced in fewer regions, so drop `--region` if nothing comes back) |
| Container Apps | `--service "Azure Container Apps" --meter "Standard"` (vCPU and memory per second, requests per million, serverless GPU per second) |
| Functions | `--service "Functions"` |
| Virtual machine or GPU VM | `--service "Virtual Machines" --sku NC4as_T4 --exclude Windows --hours <hours of use>` |
| Azure SQL serverless | `--service "SQL Database" --product "General Purpose - Serverless - Compute Gen5" --exclude Free --exclude Zone` (per vCore-hour) |
| PostgreSQL Flexible Server | `--service "Azure Database for PostgreSQL" --sku B1ms` |
| Blob Storage | `--service "Storage" --product "Blob Storage" --meter "Hot LRS Data Stored"` |
| Key Vault | `--service "Key Vault" --sku Standard --meter Operations` |
| Container Registry | `--service "Container Registry" --sku Basic` |
| Azure OpenAI or Foundry tokens | `--service "Foundry Models" --meter "<model name>"`. Meter names are cryptic, so if the rows aren't clear, link the Azure OpenAI pricing page instead |
| Log Analytics or App Insights data | `--service "Log Analytics"` |
| Front Door | `--service "Azure Front Door Service" --sku Standard --meter "Base Fees"` (regions are "Zone 1" and so on, so leave out `--region`) |
| Application Gateway / WAF | `--service "Application Gateway" --product "WAF v2" --meter "Standard Fixed"` |
| Private endpoint | `--service "Virtual Network" --sku Standard --meter "Private Endpoint"` (leave out `--region`) |
| Email from Azure Communication Services | `--service "Email" --product "Email"` (per email sent plus per MB; leave out `--region`) |
| Logic Apps (scheduled email, simple workflows) | `--service "Logic Apps" --region <region>`. Consumption runs are billed per action, so a weekly run is a few cents a month at most |

If a search comes back empty:
1. Drop `--region` to see which regions the service is priced in.
2. Loosen `--sku` or `--meter`.
3. Then try `--product` without `--service`. Note that `--product` with no `--service` is case-sensitive on the server, so match the product's exact capitalization.

## Turn prices into a monthly figure

- **Always-on** (App Service plans, VMs left running, database servers): hourly price × 730.
- **Scale to zero** (Container Apps, Functions, serverless GPU, SQL serverless): hourly price × the hours it's actually busy. Estimate busy hours from the user's answers, for example "2 people, 30 minutes a day on 20 work days = 10 hours". Show both the idle cost and the busy cost.
- **Per-second meters**: the script's monthly column assumes `--hours` of use, and it shows memory "per GiB". Multiply by the app's size, for example 0.5 vCPU and 1 GiB.
- **Then subtract the free grants**:
  - Container Apps: 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests per subscription each month.
  - Functions (Flex Consumption): a monthly free grant.
  - Azure SQL: a free serverless offer, with limits per database.
  - Static Web Apps: the Free plan.
  - Cosmos DB: a free tier, one account per subscription.
  
  Check current grant amounts on Microsoft Learn before you rely on them.
- **Show a range and the assumptions.** Round to the nearest dollar, or to $5 above $50. For example: "about $13 a month (App Service B1 Linux, always on, eastus2). Container Apps would be $0–3 at your usage, but takes about 5 seconds to wake up."

## Hidden costs to check

These are what usually make a bill bigger than the estimate:
- **A container registry** for Container Apps or App Service for containers: about $5 a month (Basic).
- **Log Analytics** data from chatty logging. Set a daily cap.
- **Private endpoints**: about $7 a month each. **Public IPs**: about $4 a month each. **NAT gateway**: about $30 a month or more.
- **Stopped VMs** that aren't deallocated still bill for compute. Disks bill even when deallocated.
- **Outbound data transfer** (egress) after the free allowance. This only matters for big downloads.
- **Minimum replicas set to 1** on Container Apps: it never scales to zero, so it bills at the idle rate all month.
- **Dev and test copies** of everything. Recommend them only when they're needed.

## Saving money, only when it applies

- **Share an App Service plan** across small apps. One B1 plan can host several low-traffic apps.
- **Reservations or a savings plan** (1 or 3 years): only for something that runs 24/7 and has done for a couple of months.
- **Spot VMs**: only for jobs that can be stopped and restarted, such as training or batch work.
- **Auto-shutdown** on dev VMs, and **auto-pause** on serverless databases.

## Actual spend (what they're paying now)

- **Portal:** Cost Management + Billing, then Cost analysis. Group by resource or resource group.
- **Budget alert:** Cost Management, then Budgets. It's free. Set it at the plan's estimate, and alert at 80% and 100%.
- **CLI:** `az consumption usage list --start-date <yyyy-mm-dd> --end-date <yyyy-mm-dd> -o table`. It needs reader access to billing data, which IT may have to grant.
- **Rightsizing advice:** `az advisor recommendation list --category Cost -o table`.
