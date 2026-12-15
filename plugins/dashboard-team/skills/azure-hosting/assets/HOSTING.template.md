# Hosting plan: <app name>

Status: Draft | Approved by <name> on <date>
Region: <armRegionName> · Subscription / resource group: <name, or "IT to decide">

## The app, in facts

| Fact | Answer | Source |
|---|---|---|
| What it is | <static site / web app / API / scheduled job / model> | scan |
| Who uses it, how often | <e.g. 4 people, a few times a week> | user |
| How fresh the data must be | <live / refreshed daily / weekly / by hand> | user |
| How the data is refreshed | <e.g. Container Apps job at 06:00 daily pulls from SQL> | user + scan |
| Who may see it | <named people / anyone in the org / public> | user |
| Data sensitivity | <public / internal / confidential / personal> | user |
| Secrets | <none / list by name, never values> | scan + user |
| Wake-up delay or downtime OK? | <yes / no> | user |
| Scheduled work | <none / what and how often> | scan + user |

## Recommended setup

| ID | Azure resource | Tier / size | Needed because | Est. monthly |
|---|---|---|---|---|
| H1 | <e.g. Static Web App> | <Free> | <serves the dashboard; built-in sign-in> | <$0> |

**Estimated total: about $<x> a month** (list price, <region>, <usage assumption>). A budget alert is set at $<x>.

## Security

Level: <P public / 1 team / 2 org / 3 sensitive>, because <audience> + <data sensitivity>.

| Control | How | Cost |
|---|---|---|
| <e.g. Sign-in limited to the 4 named people> | <Entra built-in sign-in, assignment required> | <$0> |

App roles: <none, because everyone sees the same thing and nobody edits / Viewer + Editor, because ...>
Azure access: <who gets which role on which scope; the managed identity's role on which resource>

## Not included, and when to add it

| Not included | Why not now | Add it when | Cost if added |
|---|---|---|---|
| <e.g. App Service B1> | <data is refreshed daily and opened a few times a week> | <the data must be live, or it's used all day> | <about $13/month> |

## When to grow

<One line per resource: the measurable sign to move up a tier, and the new monthly cost, e.g. "App Service B1 → B2 (about $25/month) if CPU stays above 70% at busy times".>

## Setup steps

<Who does what: IT or the user. Then numbered steps or az commands. No secret values here.>

## Open questions for IT

- <e.g. Which resource group? Any network rules for internal data?>
