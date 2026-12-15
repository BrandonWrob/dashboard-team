# Choosing Azure services

Pick the smallest option that meets a need the user actually stated. Limits and plan features change, so check Microsoft Learn before you quote an exact limit. Prices come from `scripts/azure_price.py`, not from this page.

## Common setups

Start here. Most requests match one of these rows.

| Situation | Recommend | Rough monthly cost |
|---|---|---|
| Static dashboard (this team's default build), internal, a handful of named people | Static Web Apps **Free**, with built-in sign-in and the site locked to a role you invite them to | $0 |
| Static dashboard that anyone in the org may open | Static Web Apps **Standard**, with your own Entra ID app registration limited to your tenant | about $9 |
| Static dashboard whose data refreshes on a schedule | One of the above, plus a **Container Apps job** on a cron schedule that writes the new CSV to Blob Storage or redeploys the site | about $0–2 extra |
| App whose data is refreshed on a schedule (daily or less often) and which is opened now and then | **Container Apps scaled to zero** for the app, plus a **Container Apps job** on a cron schedule for the refresh. Not App Service | $0–5 (often inside the free grant) |
| Small web app (Streamlit, Dash, Flask, Node) used now and then by a few people | Container Apps (Consumption), scaled to zero, with built-in sign-in | $0–5 (inside the free grant) |
| Web app used all day, data that must be live, or an API that's called constantly | App Service **B1 Linux**, or a spare slot on a plan the org already pays for | about $13 |
| Weekly report or email | Power Automate if the org has it. Otherwise a Functions timer or a Container Apps job, plus Azure Communication Services Email | about $0–2 |
| App that calls GPT or another hosted model | The row that fits the app, plus an Azure OpenAI or Foundry deployment (you pay per token), reached with a managed identity, not a key | the tokens it uses |
| App that runs a model itself | See `gpu.md` | |

## Compute: where the code runs

First settle the two facts SKILL.md says to always ask: how fresh the data must be, and how often people open the app. Then go through these steps in order. If the data doesn't need to be live and the app is opened now and then, the answer is containers (Container Apps scaled to zero, plus a Container Apps job for the refresh), unless step 1 applies.


1. **Is it only files (HTML, CSS, JS, CSV)?** Use **Static Web Apps**. There's no server to run or patch.
   - Free plan: built-in sign-in with Microsoft Entra ID or GitHub, small managed API functions, custom domains.
   - Standard plan (about $9 a month per app): your own Entra ID registration (the clean way to allow "anyone in our tenant"), private endpoints, an SLA.
   - Protect every route (`/*`) behind sign-in when the data is internal. The data files ship with the site, so anyone who can open the site can download them.
   - Blob Storage's static website has no sign-in at all. Use it only for public content.
2. **Does it run on a schedule or in the background, not in answer to visitors?** Use a **Container Apps job** on a cron schedule. A Functions timer also works when the code is already a Functions project. Don't keep a server running 24/7 for a job that takes a few minutes a day.
   - A scheduler inside the web app (APScheduler, node-cron and so on) forces the app to stay on all the time. When the data doesn't need to be live, move that code into a job and let the app scale to zero. That's a small code change, so say so in the plan.
3. **Is it used throughout the day, must its data be live, or does it need instant responses, websockets or long requests?** Use **App Service**.
   - Linux B1 is the floor for real use. Several apps can share one plan at no extra cost.
   - F1 (free) has no "Always On", has a daily CPU cap and no SLA. It's fine for a demo, not for something people rely on.
   - Windows plans cost more than Linux. Use Windows only when the app needs it (.NET Framework, for example).
4. **Is it opened now and then, with data that's refreshed on a schedule or by hand?** Use **Container Apps (Consumption)** and let it scale to zero. This is the usual answer for internal reports and tools.
   - When it's idle, it costs nothing.
   - Each subscription has a monthly free grant (180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests), which covers most small internal tools.
   - The trade-off is a wake-up delay: the first visit after a quiet spell takes from a few seconds to about 30, depending on the image size.
   - Setting minimum replicas to 1 removes the delay, but then it costs about as much as App Service B1.
   - It needs a container image. A Basic Container Registry costs about $5 a month, or you can use a registry the org already has.
5. **Does it need a full operating system, special software or a GPU running all the time?** Use a **Virtual Machine** as a last resort, because someone has to patch it. Turn on auto-shutdown for anything that isn't 24/7. A stopped VM keeps billing for compute until it's **deallocated**.

Kubernetes (AKS) isn't for small teams. Recommend it only when IT already runs a cluster and asks for it.

## Data

| Need | Use | Notes |
|---|---|---|
| Files the app reads that change rarely (CSV, Excel) | Ship them with the app, or put them in Blob Storage | Costs cents |
| A small relational database used now and then | Azure SQL Database **serverless** with auto-pause, or the Azure SQL free offer | The first query after a pause waits up to about a minute while it resumes |
| A small relational database used all day | PostgreSQL Flexible Server, Burstable B1ms, or Azure SQL Basic/S0 | Billed while running |
| JSON documents at large scale | Cosmos DB (free tier: one account per subscription) | Not for ordinary tables |
| SQLite | Only on App Service, with one instance | Container Apps' disk is wiped when it restarts |

Built-in backups are on by default for Azure SQL and PostgreSQL. Mention that; don't add a backup service.

## Secrets and identity

Go down this list and stop at the first step that fits:

1. **Is there a secret at all?** Use the scanner's "Secrets" line, then confirm with the user. These are not secrets: tenant IDs, client IDs, resource names, URLs, regions and feature flags. **No secret means no Key Vault.** Say so in the plan's "Not included" table.
2. **Can a managed identity replace it?**
   - A managed identity means Azure signs the app in to other Azure services, so no password or key exists anywhere.
   - It works for Storage, Azure SQL, Azure OpenAI and Foundry, Cosmos DB, Service Bus and Key Vault.
   - Prefer it over storing a key. A secret that's been removed needs no vault.
3. **Is a secret still left?** Examples: a third-party API key, an SMTP password, a partner's database password.
   - Use **Key Vault** (Standard). The app reaches it with its managed identity, through Key Vault references in its app settings.
   - It costs about $0.03 per 10,000 reads, so the reason not to add one is never cost: it's that there's nothing to protect.
   - Use one vault per app and environment.
4. **Is it a key in front-end code** (a static site, or browser JavaScript)? It can't be hidden: anyone can read it in their browser. Move the call to a small backend, such as a Static Web Apps managed function or the app's server, and keep the key there.
5. **Was a secret ever committed to git?**
   - Deleting the file doesn't remove it from the history, so rotate it.
   - Keep `.env` and `local.settings.json` in `.gitignore`.

## Sign-in and who can see it

First set the security level and decide on roles in `security.md`. That decides how much of the following is needed.


- Use the host's **built-in sign-in** with Microsoft Entra ID. App Service, Container Apps and Functions call it "Authentication", and Static Web Apps has roles and routes. Don't write login code.
- To limit sign-in to named people or a group, turn on "Assignment required" on the app's Enterprise application in Entra ID, then assign the people or group.
- Leave an app open with no sign-in only when the data is public.

## Network and security extras (usually not needed)

For an internal tool, the default is a public endpoint behind Entra sign-in. Add the following only when ORG-STANDARDS.md, IT or the data's classification requires it:
- **Private endpoints or VNet integration.** About $7 a month per endpoint, plus DNS work, and some services need a higher tier for them.
- **Front Door, Application Gateway, a WAF or Azure Firewall.** These are for public, high-traffic or targeted apps. They cost tens to hundreds of dollars a month or more, before any traffic.
- **A second region or geo-redundancy.** Only when downtime is costly and the user has said so.

## Monitoring and environments

- **Server apps:** Application Insights. Small apps usually stay inside the free monthly data allowance, and you can set a daily cap. Static sites don't need it.
- **Environments:** one production environment is enough for a small tool, and Static Web Apps gives free preview environments for pull requests. Set up separate dev, test and production only when IT requires it.

## Never for a small app without a stated need

AKS, App Service Environment or Isolated tiers, Premium tiers "for performance" with no evidence, multi-region, Front Door/App Gateway/WAF/Firewall, Dedicated HSM, Cosmos DB for tabular data, a separate dev/test/prod set, and a GPU for an app that calls a hosted model.
