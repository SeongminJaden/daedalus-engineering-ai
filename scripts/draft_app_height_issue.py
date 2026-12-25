"""Draft one source-bound APP sampled-height finding for manual verification."""
import argparse
import json
from pathlib import Path

from scripts.audit_app_spatial_texture import hotspots
from scripts.bind_beta_evidence_receipt import sha
from scripts.build_app_return_evidence import STRESS_SOURCES
from scripts.plan_app_input_controls import read_pinned
from scripts.validate_app_spatial_rows import texture_rows_consistent


def draft(packet):
    if packet.get("schema") != "daedalus.app_return_evidence.v1" or packet.get("case_id") not in STRESS_SOURCES:
        raise ValueError("Expected registered APP stress packet")
    case = packet["case_id"]
    pins = {r["file"]: r for r in read_pinned("app-input-limits-v1.json")["cases"]}
    pin = pins[STRESS_SOURCES[case]]
    if pin.get("status") != "verified":
        raise ValueError("Unverified source")
    source, output = sha(pin["sha256"]), sha(packet.get("supplied_sha256"))
    screen, measurement = packet.get("texture_registration"), packet.get("measurement")
    for item in (screen, measurement):
        if (not isinstance(item, dict) or sha(item.get("source_sha256")) != source
                or sha(item.get("supplied_sha256")) != output):
            raise ValueError("Source or output binding mismatch")
    if (screen.get("schema") != "daedalus.app_spatial_texture.v1"
            or screen.get("status") != "measured" or not texture_rows_consistent(screen)
            or screen.get("height_tolerance_mm") != .1):
        raise ValueError("Registered complete spatial measurement required")
    groups = hotspots(screen["rows"], .1, "height_abs_error_mm")
    count = sum(g["probes"] for g in groups)
    if not count:
        raise ValueError("No sampled height finding")
    lines = [
        "# APP sampled height deviation — local draft", "",
        "## Run identity",
        "- Verify and add the actual APP build, job, timestamp, device and preset.",
        f"- Source case: {case} ({STRESS_SOURCES[case]})",
        f"- Input SHA-256: {source}", f"- Result SHA-256: {output}", "",
        "## Reproduction",
        "1. Verify the authorized source and returned GLB hashes.",
        "2. Record the APP operation and settings and reproduce on an approved host.",
        f"3. Run `python -m scripts.build_app_return_evidence {case} RETURNED.glb "
        "--tolerance 2 --texture-registration`.", "",
        "## Expected and observed",
        "Expected: the sampled surface heights remain within the local 0.1 mm screen.",
        f"Observed locally: {count}/289 paired XY probes exceed the screen; "
        f"peak absolute deviation {screen['max_height_delta_mm']:.6f} mm.",
        "This is a sampled comparison, not a continuous surface error or verified product defect.",
        "", "## Sampled regions",
    ]
    for g in groups[:3]:
        lines.append(f"- {g['probes']} probes, X {g['x_range_m']} m, Y {g['y_range_m']} m, "
                     f"peak {g['height_abs_error_mm']:.6f} mm.")
    lines.extend(["", "## Evidence",
                  "- Attach only authorized synthetic files and redacted screenshots.",
                  "- Optimizer log is service-managed; receipt unverified.",
                  "- Verify service provenance and repeat frequency before manual submission."])
    return dict(schema="daedalus.app_height_issue_draft.v1", status="local_draft",
                source_sha256=source, supplied_sha256=output, affected_probes=count,
                markdown="\n".join(lines) + "\n", service_issue_verified=False, submission_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    args = parser.parse_args()
    print(json.dumps(draft(json.loads(args.packet.read_text())), indent=2, allow_nan=False))
