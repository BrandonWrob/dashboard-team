#!/usr/bin/env python3
"""Look up Azure list prices from the public Retail Prices API (no login needed).

Examples:
  azure_price.py --service "Azure App Service" --product "Basic Plan - Linux" --region eastus
  azure_price.py --service "Virtual Machines" --sku NC4as_T4_v3 --region eastus --hours 160
  azure_price.py --product "Static Web Apps"
  azure_price.py --service "Azure Container Apps" --region eastus --meter "Active Usage"

Prices are pay-as-you-go list prices in USD unless --currency is given. They leave out
free grants, enterprise discounts, reservations and tax. Matching on --product, --sku and
--meter is case-insensitive "contains".
"""
import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://prices.azure.com/api/retail/prices"
MAX_PAGES = 30  # 1,000 rows a page


def fetch(odata_filter, currency):
    params = {"api-version": "2023-01-01-preview", "$filter": odata_filter}
    if currency:
        params["currencyCode"] = currency
    url = API + "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    for _ in range(MAX_PAGES):
        with urllib.request.urlopen(url, timeout=30) as response:
            page = json.load(response)
        yield from page.get("Items", [])
        url = page.get("NextPageLink")
        if not url:
            return
    print(f"(stopped after {MAX_PAGES} pages: narrow the search)", file=sys.stderr)


def monthly(item, hours):
    """Monthly cost at `hours` of use, for units where that is meaningful."""
    unit, price = item["unitOfMeasure"], item["retailPrice"]
    if unit in ("1 Hour", "1/Hour"):
        return price * hours
    if unit in ("1 Second", "1 GiB Second"):
        return price * 3600 * hours
    if unit in ("1/Month", "1 Month", "1 GB/Month", "1 GiB/Month"):
        return price
    if unit in ("1/Day", "1 Day"):
        return price * 730 / 24  # billed per day whether used or not
    return None


# Names people (and agents) often use, mapped to the API's serviceName (and a product filter where needed).
ALIASES = {
    "azure static web apps": ("Azure App Service", "Static Web Apps"),
    "static web apps": ("Azure App Service", "Static Web Apps"),
    "static web app": ("Azure App Service", "Static Web Apps"),
    "app service": ("Azure App Service", None),
    "container apps": ("Azure Container Apps", None),
    "azure container app": ("Azure Container Apps", None),
    "azure functions": ("Functions", None),
    "function apps": ("Functions", None),
    "azure key vault": ("Key Vault", None),
    "azure sql": ("SQL Database", None),
    "azure sql database": ("SQL Database", None),
    "postgresql": ("Azure Database for PostgreSQL", None),
    "azure container registry": ("Container Registry", None),
    "acr": ("Container Registry", None),
    "azure storage": ("Storage", None),
    "blob storage": ("Storage", None),
    "azure blob storage": ("Storage", None),
    "application insights": ("Log Analytics", None),
    "azure monitor": ("Log Analytics", None),
    "azure front door": ("Azure Front Door Service", None),
    "front door": ("Azure Front Door Service", None),
    "azure application gateway": ("Application Gateway", None),
    "azure virtual machines": ("Virtual Machines", None),
    "vm": ("Virtual Machines", None),
    "azure openai": ("Foundry Models", None),
    "private endpoint": ("Virtual Network", None),
    "azure communication services": ("Email", "Email"),
    "communication services": ("Email", "Email"),
    "azure communication services email": ("Email", "Email"),
    "acs": ("Email", "Email"),
    "azure logic apps": ("Logic Apps", None),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--service", help='exact serviceName, e.g. "Virtual Machines"')
    parser.add_argument("--region", help="armRegionName, e.g. eastus, westeurope (default: any)")
    parser.add_argument("--product", help="productName contains")
    parser.add_argument("--sku", help="skuName or armSkuName contains")
    parser.add_argument("--meter", help="meterName contains")
    parser.add_argument("--exclude", action="append", default=[], help="drop rows whose product/sku/meter contains this (repeatable)")
    parser.add_argument("--spot", action="store_true", help="include Spot and Low Priority rows (hidden by default)")
    parser.add_argument("--reservation", action="store_true", help="show reservation prices instead of pay-as-you-go")
    parser.add_argument("--hours", type=float, default=730, help="hours of use a month for the estimate (default 730 = always on)")
    parser.add_argument("--currency", help="e.g. EUR, GBP (default USD)")
    parser.add_argument("--limit", type=int, default=40, help="rows to print (default 40)")
    args = parser.parse_args()

    if not (args.service or args.product):
        parser.error("give --service or --product")
    if args.service and args.service.strip().lower() in ALIASES:
        service, product = ALIASES[args.service.strip().lower()]
        print(f'Note: --service "{args.service}" is listed as "{service}"'
              + (f' (product "{product}")' if product and not args.product else "") + ".")
        args.service = service
        args.product = args.product or product

    def query(region):
        clauses = [f"priceType eq '{'Reservation' if args.reservation else 'Consumption'}'"]
        if args.service:
            clauses.append(f"serviceName eq '{args.service}'")
        if region:
            clauses.append(f"armRegionName eq '{region}'")
        if args.product and not args.service:
            # The API's contains() is case-sensitive, so only use it to narrow; match properly below.
            clauses.append(f"contains(productName, '{args.product}')")

        def has(text, needle):
            return needle is None or needle.lower() in (text or "").lower()

        excluded = [e.lower() for e in args.exclude] + ([] if args.spot else ["spot", "low priority"])
        rows, seen = [], set()
        try:
            for item in fetch(" and ".join(clauses), args.currency):
                label = f"{item['productName']} {item['skuName']} {item['meterName']}".lower()
                if not (has(item["productName"], args.product)
                        and (has(item["skuName"], args.sku) or has(item.get("armSkuName"), args.sku))
                        and has(item["meterName"], args.meter)):
                    continue
                if any(e in label for e in excluded):
                    continue
                key = (item["productName"], item["skuName"], item["meterName"], item["armRegionName"],
                       item["retailPrice"], item["unitOfMeasure"], item.get("tierMinimumUnits"), item.get("reservationTerm"))
                if key in seen:
                    continue
                seen.add(key)
                rows.append(item)
        except (urllib.error.URLError, TimeoutError) as error:
            print(f"Couldn't reach the Azure Retail Prices API ({error}). Use the pricing calculator: "
                  "https://azure.microsoft.com/pricing/calculator/", file=sys.stderr)
            return 2

        return rows

    rows = query(args.region)
    if rows is None:
        return 2
    if not rows and args.region:
        rows = query(None)
        if rows is None:
            return 2
        if rows:
            print(f"Note: nothing priced in {args.region}; showing all regions. Pick the nearest or the org's region.")

    if not rows:
        print("No prices matched. Loosen --product/--sku/--meter, or check the --service name: "
              "the table in references/costs.md has the exact names and commands.")
        return 1

    rows.sort(key=lambda i: (i["productName"], i["meterName"], i.get("tierMinimumUnits") or 0, i["retailPrice"]))
    currency = rows[0]["currencyCode"]
    print(f"{len(rows)} price rows ({currency}, list price{', reservation' if args.reservation else ''})."
          f" Monthly column assumes {args.hours:g} hours of use.\n")
    print("region | product | sku | meter | price | ~monthly")
    for item in rows[: args.limit]:
        tier = item.get("tierMinimumUnits") or 0
        price = f"{item['retailPrice']:g} per {item['unitOfMeasure']}"
        if tier:
            price += f" (after the first {tier:g})"
        if item.get("reservationTerm"):
            price += f" ({item['reservationTerm']} term)"
        estimate = monthly(item, args.hours) if not item.get("reservationTerm") else None
        estimate = f"{estimate:,.2f}" if estimate is not None and not tier else "-"
        if estimate != "-" and "GiB" in item["unitOfMeasure"]:
            estimate += " per GiB"
        elif estimate != "-" and "GB" in item["unitOfMeasure"]:
            estimate += " per GB"
        print(f"{item['armRegionName'] or 'global'} | {item['productName']} | {item['skuName']} | "
              f"{item['meterName']} | {price} | {estimate}")
    if len(rows) > args.limit:
        print(f"... {len(rows) - args.limit} more rows: narrow with --sku, --meter or --region, or raise --limit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
