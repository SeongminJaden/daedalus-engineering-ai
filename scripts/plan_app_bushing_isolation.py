"""Plan a cloud-only APP comparison of an authored workcell and one static leaf."""
import argparse
import json
from pathlib import Path

from scripts import study_workcell_packed_material as material
from scripts.isolate_workcell_bushing import isolate
from scripts import preflight_app_input_limits as preflight
from scripts.plan_app_workcell_pair import digest


def inputs():
    source, _ = material.build()
    name = material.texture.bank.NAMES[0]
    small = isolate(source, name)
    return name, {"full_workcell": source, "static_bushing": small}


def plan(history=None):
    name, blobs = inputs()
    reports = {key: preflight.audit(blob) for key, blob in blobs.items()}
    if reports["full_workcell"]["sha256"] == reports["static_bushing"]["sha256"]:
        raise ValueError("APP controls must have distinct input identities")
    seen = set()
    ids = set()
    if history is not None:
        if not isinstance(history, list):
            raise ValueError("Expected a declared APP history list")
        for row in history:
            if (not isinstance(row, dict) or row.get("track") != "APP" or not digest(row.get("source_sha256"))
                    or not isinstance(row.get("run_id"), str) or not row["run_id"].strip()
                    or row["run_id"] in ids or row.get("status") not in ("completed", "pending", "failed")):
                raise ValueError("Invalid or duplicate APP history receipt")
            ids.add(row["run_id"])
            seen.add(row["source_sha256"])
    rows = []
    for key, report in reports.items():
        blockers = []
        if history is None:
            blockers.append("app_history_unverified")
        if report["sha256"] in seen:
            blockers.append("previous_app_input")
        if not report["within_conservative_limits"]:
            blockers.append("input_limit")
        rows.append(dict(case=key, input=report, blockers=blockers))
    return dict(schema="daedalus.app_bushing_isolation_plan.v1", node=name, cases=rows,
                track="APP", execution_verified=False, spending_authorized=False,
                required_checks=["host approval and desktop license", "eligible cloud GPU and driver",
                                 "current quote, credit balance and explicit cloud authorization",
                                 "verified shutdown and residual cost plan", "live APP history and preset"],
                scope="Authored synthetic inputs only. The isolated leaf excludes scene animation and context. "
                      "Input counts do not establish GPU memory, optimizer quality or APP execution.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--history", type=Path, help="Private declared APP receipts only")
    p.add_argument("--output-dir", type=Path, help="Optional new local directory for authored input GLBs")
    args = p.parse_args()
    result = plan(json.loads(args.history.read_text()) if args.history else None)
    if args.output_dir:
        _, blobs = inputs()
        args.output_dir.mkdir(parents=True, exist_ok=False)
        for key, blob in blobs.items():
            (args.output_dir / (key + ".glb")).write_bytes(blob)
    print(json.dumps(result, indent=2, allow_nan=False))
