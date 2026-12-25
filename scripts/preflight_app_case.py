"""Verify one local APP candidate against pinned source and payload manifests."""
import argparse
import json
from pathlib import Path

from scripts.estimate_app_input_payload import inspect
from scripts.plan_app_input_controls import plan, read_pinned


def preflight(case_id, blob, payload_limit_bytes, completed_sha256=(), attested_sha256=()):
    proposal = plan(payload_limit_bytes, completed_sha256, attested_sha256)
    cases = [r for r in proposal["rows"] if r["case_id"] == case_id]
    if len(cases) != 1:
        raise ValueError("Unknown or ambiguous APP case")
    row = cases[0]
    limits = next(r for r in read_pinned("app-input-limits-v1.json")["cases"] if r["file"] == row["file"])
    payload = next(r for r in read_pinned("app-input-payload-v1.json")["cases"] if r["file"] == row["file"])
    measured = inspect(limits, blob, include_limits=True)
    input_limits = measured.pop("input_limits")
    if not input_limits["below_reference_limits"]:
        raise ValueError("Input exceeds the current desktop reference limits")
    for key in ("sha256", "unique_meshes", "unique_accessors", "packed_accessor_bytes",
                "rgba8_full_mip_bytes", "hypothetical_payload_bytes"):
        if measured[key] != payload[key]:
            raise ValueError(f"Payload mismatch for {key}")
    return dict(schema="daedalus.app_case_preflight.v1", case_id=case_id, file=row["file"],
                sha256=measured["sha256"], proposal_status=row["status"],
                local_bytes_verified=True, payload=measured, input_limits=input_limits,
                submission_authorized=False,
                required_external_checks=["host approval", "current guide and device eligibility",
                                          "live quote and balance", "bounded cloud session"],
                scope="Local integrity only. Completion declarations are not service receipts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_id")
    parser.add_argument("glb", type=Path)
    parser.add_argument("--payload-limit-bytes", type=int, required=True)
    parser.add_argument("--completed-sha256", action="append", default=[])
    parser.add_argument("--verified-completion", type=Path, action="append", default=[])
    args = parser.parse_args()
    from scripts.bind_app_control_completion import planned_completion
    attested = [planned_completion(json.loads(path.read_text())) for path in args.verified_completion]
    print(json.dumps(preflight(args.case_id, args.glb.read_bytes(), args.payload_limit_bytes,
                               args.completed_sha256, attested), indent=2))
