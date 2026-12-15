# Brief: <dashboard name>

Status: draft  <!-- draft | approved -->
Approved: <date>
Owner: <who asked for it>

## Purpose
<One or two sentences: who uses it, how often, and what they decide with it.>

## Data
- Source: <file, database, spreadsheet, API>
- Refresh: <how often the data changes, and how it gets updated>
- Columns used: <list>
- Sensitive fields: <none, or which; these never go in chat or git>

## In scope (v1)
Each item answers one question. The build shows nothing that isn't listed here.

| ID | Item | Question it answers | Details |
|----|------|---------------------|---------|
| K1 | <KPI name> | <question> | <calculation, compared with what> |
| C1 | <chart name> | <question> | <chart type, x / y, breakdown> |
| T1 | <table name> | <question> | <columns, sort, row limit> |
| F1 | <filter name> | <question> | <values, default. Every panel on its page responds to every value> |

## Pages
Every filter on a page applies to every panel on it, for every value. One page unless panels need different filters.

| Page | Purpose | Filters | Items |
|------|---------|---------|-------|
| Overview (index.html) | <what this page answers> | F1 | K1, K2, C1, T1 |

## Layout
<One wireframe per page.>
```
+------------------------------------------------------------+
| Title                           as of <date>  [F1 ▾]       |
+--------------+--------------+--------------+---------------+
| K1           | K2           | K3           | K4            |
+--------------+--------------+--------------+---------------+
| C1 (wide)                                  | C2            |
|                                            |               |
+--------------------------------------------+---------------+
| T1                                                         |
+------------------------------------------------------------+
```

## Later (not in v1)
| Idea | Why it waits |
|------|--------------|
| <idea> | <reason> |

## Change log
- <date>: v1 brief approved.
