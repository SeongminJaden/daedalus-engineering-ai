"""Estimate the proposed APP sessions from public Azure retail prices."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "docs/physical_ai/azure-app-retail-prices-v1.json"
SKUS = {
    "quarter": "Standard_NC36ds_xl_RTXPRO6000BSE_v6",
    "full": "Standard_NC144ds_xl_RTXPRO6000BSE_v6",
}
REGION = "koreacentral"


def select(items):
    rates = {}
    for label, sku in SKUS.items():
        meter = "NC36dsxlRTX6kv6" if label == "quarter" else "NC144dsxlRTX6kv6"
        matches = [r for r in items if r.get("armSkuName") == sku
                   and r.get("armRegionName") == REGION and r.get("currencyCode") == "USD"
                   and r.get("type") == "Consumption" and r.get("unitOfMeasure") == "1 Hour"
                   and r.get("productName") == "Virtual Machines NCdsxlRTX6kv6"
                   and r.get("skuName") == meter and r.get("meterName") == meter
                   and r.get("isPrimaryMeterRegion") is True]
        if len(matches) != 1:
            raise ValueError("Expected one Linux on-demand retail meter for " + sku)
        row = matches[0]
        price = Decimal(str(row["retailPrice"]))
        if not price.is_finite() or price <= 0:
            raise ValueError("Invalid retail rate")
        rates[label] = {k: row[k] for k in ("armSkuName", "armRegionName", "currencyCode", "type",
                        "unitOfMeasure", "meterId", "effectiveStartDate", "productName", "skuName", "meterName")}
        rates[label]["retailPrice"] = str(price)
        rates[label]["isPrimaryMeterRegion"] = True
    return rates


def fetch():
    query = ("armRegionName eq 'koreacentral' and serviceName eq 'Virtual Machines' and "
             "(armSkuName eq 'Standard_NC36ds_xl_RTXPRO6000BSE_v6' or "
             "armSkuName eq 'Standard_NC144ds_xl_RTXPRO6000BSE_v6')")
    url = "https://prices.azure.com/api/retail/prices?" + urllib.parse.urlencode(
        {"$filter": query, "currencyCode": "'USD'"})
    with urllib.request.urlopen(url, timeout=20) as response:
        data = json.load(response)
    if data.get("NextPageLink"):
        raise ValueError("Incomplete retail price response")
    return select(data["Items"])


def estimate(rates, quarter_h=2, full_h=8, extras=10, reserve_percent=20):
    q, f, e, p = map(lambda x: Decimal(str(x)), (quarter_h, full_h, extras, reserve_percent))
    if any(not x.is_finite() or x < 0 for x in (q, f, e, p)):
        raise ValueError("Invalid budget input")
    compute = q * Decimal(rates["quarter"]["retailPrice"]) + f * Decimal(rates["full"]["retailPrice"])
    return dict(compute_usd=str(compute), assumed_extras_usd=str(e),
                reserve_percent=str(p), estimated_usd=str((compute + e) * (1 + p / 100)),
                account_quote_verified=False, spending_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Read public retail prices without creating resources")
    args = parser.parse_args()
    rates = fetch() if args.refresh else select(json.loads(SNAPSHOT.read_text())["rates"].values())
    print(json.dumps(dict(rates=rates, estimate=estimate(rates)), indent=2))
