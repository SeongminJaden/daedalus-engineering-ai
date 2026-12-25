"""Estimate APP VM compute only from a dated public Azure list-price snapshot."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from scripts.check_app_cloud_session_plan import amount

SNAPSHOT = Path(__file__).resolve().parents[1] / "docs/physical_ai/azure-nc-list-rates-20261225.json"
SHA = "d43e4217d0874a1fe7fe4a808c74a468be0337a64a3e2197696ed06660b3be5b"


def estimate(fractional_minutes, full_minutes):
    raw = SNAPSHOT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Public price snapshot changed")
    data = json.loads(raw)
    if data["schema"] != "daedalus.azure_public_list_rates.v1" or data["currency"] != "USD":
        raise ValueError("Unexpected snapshot")
    durations = {"fractional": [fractional_minutes], "full": list(full_minutes)}
    if not durations["full"]:
        raise ValueError("At least one full session required")
    rows, total = [], Decimal(0)
    for size, sessions in durations.items():
        rate = amount(data["meters"][size]["usd_per_hour"])
        for minutes in sessions:
            if type(minutes) is not int or not 0 <= minutes <= 120:
                raise ValueError("Expected 0–120 minutes per session")
            cost = rate * Decimal(minutes) / 60
            total += cost
            rows.append(dict(size=size, minutes=minutes, compute_usd=str(cost)))
    return dict(schema="daedalus.app_azure_list_estimate.v1", snapshot_sha256=SHA,
                observed_on=data["observed_on"], region=data["region"], currency="USD",
                sessions=rows, compute_usd=str(total),
                excluded_unknown=["storage and residual disks", "network", "graphics and application licenses",
                                  "tax", "other charges"],
                live_account_quote_verified=False, spending_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fractional-minutes", type=int, default=120)
    p.add_argument("--full-minutes", type=int, nargs="+", default=[120]*4)
    args = p.parse_args()
    print(json.dumps(estimate(args.fractional_minutes, args.full_minutes), indent=2))
