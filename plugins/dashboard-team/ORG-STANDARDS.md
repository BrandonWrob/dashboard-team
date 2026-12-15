# Org standards

This is the only file an admin normally edits. Every skill reads it before it designs or builds anything.
Change a value here and the next dashboard follows it. Leave a line as "default" to keep the built-in choice.

## Brand
- Primary font: default (system UI stack). To use a brand font, name it here and put the font files in the starter's `styles/fonts/`.
- Accent color: #2563EB
- Logo: none. To add one, give a path or URL here; it goes in the header at 24px high.
- Product or team name shown in the header: none

## Data colors
Categorical series, in this order (checked for contrast and color-blind separation; change them as a set):
#2563EB, #D97706, #0D9488, #7C3AED, #DB2777, #65A30D
- Good / bad status: #15803D / #B91C1C (always paired with an arrow or a sign, never color alone)

## Stack
- Default: static site (HTML + CSS + JavaScript modules + Chart.js, no build step). Runs from any web server and deploys to Azure Static Web Apps as is.
- If the user's project already uses another stack (React, Streamlit, Power BI and so on), follow that project instead.

## Scope limits for a first version
- Headline numbers (KPI tiles): at most 5
- Charts: at most 4
- Tables: at most 1
- Filters: at most 3 per page
- Pages: at most 3 (most dashboards need one; a second page is for panels that need different filters)
The user can go past these after seeing v1. The limits only stop v1 from being crowded.

## Data and access
- Real data with personal or confidential information must not be pasted into chat or committed to git. Use a sample file with the same columns.

## Hosting (Azure)
The azure-hosting skill follows these. Fill in the "not set" lines for your org.
- Default region: not set (the skill asks, and suggests the region closest to most users)
- Subscription and resource group for team apps: not set (the plan lists it as a question for IT)
- Who creates resources: IT, from the approved HOSTING.md (change to "the user, in their own resource group" if users may)
- Monthly cost per app that needs IT approval: over $50
- Sign-in for anything internal: Microsoft Entra ID, through the host's built-in sign-in
- Network: public endpoint behind sign-in. If IT requires private endpoints for confidential data, say so here.
- Required tags on every resource: owner, app
- Secrets: Key Vault or managed identity, never in code, app files or chat
