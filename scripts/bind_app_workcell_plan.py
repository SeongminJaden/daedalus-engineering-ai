"""Bind a desktop workcell plan to local source and settings bytes."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.plan_app_workcell_pair import plan


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def bind(receipts, settings_bytes, build, root=ROOT):
    if not isinstance(build, str) or not build.strip():
        raise ValueError("Desktop build identity required")
    settings = json.loads(settings_bytes)
    if not isinstance(settings, dict) or not settings:
        raise ValueError("Nonempty settings object required")
    settings_hash = sha256(settings_bytes)
    result = plan(receipts)
    for row in receipts:
        if row["build"] != build or row["settings_sha256"] != settings_hash:
            raise ValueError("Receipt build or settings bytes differ")
    for name, expected in PINS.items():
        if sha256((root / name).read_bytes()) != expected:
            raise ValueError("Local source differs from pinned input: " + name)
    next_case = result["next_case"]
    return dict(schema="daedalus.app_bound_workcell_plan.v1", plan=result,
                next_source_sha256=PINS.get(next_case), settings_sha256=settings_hash,
                build=build, execution_verified=False, spending_authorized=False,
                scope="Local byte identity and declared receipts only. Host, price, "
                      "output authenticity and authorization require separate verification.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipts", type=Path)
    parser.add_argument("settings", type=Path)
    parser.add_argument("--build", required=True)
    args = parser.parse_args()
    print(json.dumps(bind(json.loads(args.receipts.read_bytes()), args.settings.read_bytes(),
                          args.build), indent=2))
