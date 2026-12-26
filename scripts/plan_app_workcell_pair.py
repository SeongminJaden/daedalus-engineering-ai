"""Plan one paired desktop workcell experiment from declared manual receipts."""
import argparse
import json
import re
from pathlib import Path

from scripts.check_complex_workcell_bore_resolution import PINS

CASES=tuple(PINS)


def digest(value):
    return isinstance(value,str) and re.fullmatch(r"[0-9a-f]{64}",value) is not None


def plan(receipts):
    if not isinstance(receipts,list):
        raise ValueError("Expected manual receipt list")
    by_source={}
    run_ids=set()
    settings=None
    for row in receipts:
        name=row.get("file")
        if name not in PINS or name in by_source or row.get("source_sha256")!=PINS[name]:
            raise ValueError("Unknown, duplicate or changed source")
        rid=row.get("run_id")
        if not isinstance(rid,str) or not rid or rid in run_ids:
            raise ValueError("Unique run ID required")
        run_ids.add(rid)
        if not digest(row.get("settings_sha256")) or not isinstance(row.get("build"),str) or not row["build"]:
            raise ValueError("Build and settings identity required")
        signature=(row["build"],row["settings_sha256"])
        if settings is None:
            settings=signature
        elif signature!=settings:
            raise ValueError("Paired build or settings differ")
        if row.get("status") not in ("completed","failed","pending"):
            raise ValueError("Unknown run status")
        if row["status"]=="completed" and (not digest(row.get("output_sha256")) or
                row.get("output_verified") is not True or row.get("measurement_complete") is not True):
            raise ValueError("Completed run needs output and measurement evidence")
        by_source[name]=row
    if CASES[1] in by_source and by_source.get(CASES[0],{}).get("status")!="completed":
        raise ValueError("High-detail run lacks completed baseline")
    baseline=by_source.get(CASES[0],{}).get("status")
    second=by_source.get(CASES[1],{}).get("status")
    next_case=CASES[0] if baseline is None else CASES[1] if baseline=="completed" and second is None else None
    return dict(schema="daedalus.app_workcell_pair_plan.v1",next_case=next_case,
                declared_status={n:by_source.get(n,{}).get("status","not_recorded") for n in CASES},
                execution_verified=False,spending_authorized=False,
                required_external_checks=["APP host approval and eligible cloud GPU",
                    "current guide, quote, balance and reserved credits","bounded shutdown and separate cloud authorization"],
                scope="Declared manual receipts only. Compare each output to its own source, "
                      "then compare matched settings. No automatic retries or launches are authorized.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipts",type=Path,nargs="?")
    args=p.parse_args()
    print(json.dumps(plan(json.loads(args.receipts.read_text()) if args.receipts else []),indent=2))
