# Security: the right level, not the most

Pick one level for the app from who uses it and how sensitive its data is, then apply that level's controls and no more. Every level keeps the basics.

Too little security leaks data. Too much costs money, slows the app down and gets switched off by frustrated users. Both are mistakes.

## The basics (every app, always, $0)

- HTTPS only. It's on by default on every host covered here. Never turn it off.
- No secrets in code, in front-end files or in git. Use a managed identity first, and Key Vault for what's left (see services.md).
- Managed identities and people get the narrowest Azure role on the narrowest scope (see "Azure RBAC").
- A budget alert. An unexpected bill is often the first sign of misuse.

## Step 1: pick the level

Find the audience row and the sensitivity column, and use the level where they meet. When the user isn't sure about sensitivity, ask one question: "Would it be a problem if this leaked outside the team?" If yes, treat it as confidential.

| Who uses it ↓ / Data → | Public | Internal | Confidential, personal or regulated |
|---|---|---|---|
| Anyone on the internet | **P** | not allowed: internal data needs sign-in | not allowed |
| A team (named people, up to about 20) | **P** | **1 Team** | **3 Sensitive** |
| The whole org, or several teams | **P** | **2 Org** | **3 Sensitive** |
| People outside the org (partners, clients) | **P** | **2 Org**, plus guest accounts | **3 Sensitive**, plus guest accounts. Check with IT first |

Confidential data includes salaries, health data, customer personal details, unreleased financials and anything under a contract or regulation (HIPAA, GDPR and the like). If ORG-STANDARDS.md defines data classes, use those instead.

## Step 2: apply the level's controls

Each control lists its monthly cost, so the user sees what the level costs.

### P: Public data, anyone can see it

- No sign-in.
- Hosting has no write access to anything. A public page that saves input needs validation and rate limiting, so treat that as a different app and ask.
- Leave out: sign-in, Key Vault without secrets, WAF or Front Door (until there's real traffic or abuse), private networking.
- **Extra cost: $0**

### 1: Team (named people, internal data)

| Control | How | Cost |
|---|---|---|
| Sign-in with work accounts | The host's built-in Microsoft Entra ID sign-in | $0 |
| Only these people get in | "Assignment required" on the Entra app, with the people assigned, or role invitations on Static Web Apps Free | $0 |
| Owner access to the Azure resources | The app's owner gets Contributor on the app's own resource group. One backup person also gets Contributor | $0 |

- Leave out: app roles (unless step 3 says otherwise), private endpoints, WAF, Defender plans, extra audit logging, a separate security review.
- **Extra cost: $0**

### 2: Org (many people or several teams, internal data)

Everything in level 1, plus:

| Control | How | Cost |
|---|---|---|
| Access through an Entra **group**, not named people | IT owns the group, so access follows people joining and leaving | $0 |
| "Anyone in the org" sign-in, if that's the audience | On Static Web Apps this needs Standard, with your own Entra registration limited to your tenant | about $9 a month on Static Web Apps, $0 on other hosts |
| IT owns the resource group | The app owner gets Contributor on the resource group, the wider team gets Reader, and nobody is Owner at subscription level | $0 |
| A record of who did what | Entra already logs sign-ins for free. Add Application Insights for server apps, with a daily cap | $0–3 |
| Guests, if people outside the org need access | Entra B2B guest invitations, added to the same group | $0 (check the org's guest policy with IT) |

- Leave out: private endpoints and WAF, unless IT requires them for internal apps.
- **Extra cost: $0–12 a month**

### 3: Sensitive (confidential, personal or regulated data, any audience)

Everything in level 2, plus:

| Control | How | Cost |
|---|---|---|
| Ask IT before building | They may have rules: approved regions, required network setup, a security review. Write the answers in HOSTING.md | $0 |
| Region the data must stay in | Set by IT or by regulation | $0 |
| MFA and device rules at sign-in | Conditional Access in Entra, set by IT. It usually comes with the org's Microsoft 365 licenses (Entra ID P1). Don't recommend buying licenses: ask IT | $0 if the org has it |
| Private networking, **if IT requires it** | A private endpoint for each data service, and VNet integration on the app. This often needs a higher tier, such as Static Web Apps Standard | about $7 a month per endpoint, plus any tier change |
| Data access logs kept | Diagnostic settings to Log Analytics on the data stores. Keep retention at what IT requires, not forever | typically $1–10 a month |
| Defender for Cloud plans, **if IT requires them** | Turned on per resource type | from a few dollars a month per resource. Price it before recommending |
| Least data | Only the columns and rows the app needs. Mask or aggregate personal details (for example by region, not by person) | $0, and the cheapest control there is |

- **Extra cost: $0 to about $50 a month**, depending on what IT requires. Price each item.

## Step 3: does it need roles (RBAC)?

There are two kinds of role-based access control, and they answer different questions.

### App roles: who can do what inside the app

Ask two questions:

1. **Does everyone see the same thing?**
2. **Can anyone change data** (upload, edit, approve, delete)?

| Answers | Needs | Cost |
|---|---|---|
| Same view for everyone, read-only | **No app roles.** Sign-in plus the allowed people or group is the whole access control | $0 |
| Same view, but some people upload or edit | **Two roles**, such as Viewer and Editor, as Entra app roles assigned to groups. On Static Web Apps, use its built-in roles. The app checks the role on every change, on the server | $0 |
| Different people see different data (each rep sees only their own region, managers see all) | **Roles plus filtering on a server.** A static dashboard can't do this: its data files go to everyone who signs in, and hiding a filter isn't security. Either give each audience its own deployment with only its data, or use a small backend that filters by the user's role | $0–5 a month (a second Static Web App, or a Container App) |

If the app is this team's static dashboard, filtering per person changes how it's built, not just where it's hosted. Tell the user that plainly, give both options with their prices (separate deployments per audience, or the dashboard rebuilt with a small backend), and treat the choice as a brief change through the `dashboard-brief` skill.

Don't add roles "for later". One role that nobody uses is clutter in the security model, the same way an unused panel is clutter on a dashboard.

### Azure RBAC: who can manage the Azure resources

This is always least privilege, scaled to the level:

| Who | Team (level 1) | Org or sensitive (levels 2–3) |
|---|---|---|
| The app's owner | Contributor on the app's resource group | Contributor on the app's resource group. IT keeps Owner |
| Others who need to look | Not needed | Reader on the resource group, through a group |
| The app's managed identity | A data role on **one resource**: Storage Blob Data Reader (or Contributor if it writes), Key Vault Secrets User, or the database's own Entra user with read-only rights where possible | the same |
| Never | Owner or Contributor at subscription level for an app, keys or connection strings shared in chat or email, or a managed identity with Contributor | the same |

## What to say to the user

State the level in one sentence, with what it means, before you recommend controls. For example: "This is a team app with internal data, so sign-in limited to the 4 of you is enough. That's free. Private networking and a firewall would add about $40 a month and protect against nothing this app faces."

If the user asks for more security than the level needs, explain the cost and what it would and wouldn't protect against. If they still want it, it's their call: add it to the plan.

If they ask for less than the level needs, such as dropping sign-in on internal data, say no, and explain why in one sentence. The basics, and sign-in on anything that isn't public, aren't up for trade.
