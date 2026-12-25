"""Draft one local texture finding for manual service verification."""
import argparse
import json
from pathlib import Path

from scripts.analyze_app_texture_attribution import analyze
from scripts.bind_beta_evidence_receipt import sha
from scripts.build_app_return_evidence import STRESS_SOURCES
from scripts.plan_app_input_controls import read_pinned

MECHANISMS = ("image", "mapping", "mixed", "combined_subthreshold")


def draft(packet, mechanism):
    if packet.get("schema") != "daedalus.app_return_evidence.v1" or mechanism not in MECHANISMS:
        raise ValueError("Expected APP packet and one failure mechanism")
    case = packet.get("case_id")
    if case not in STRESS_SOURCES:
        raise ValueError("Expected a registered stress case")
    pins = {r["file"]: r for r in read_pinned("app-input-limits-v1.json")["cases"]}
    pin = pins[STRESS_SOURCES[case]]
    if pin.get("status") != "verified":
        raise ValueError("Unverified source")
    source = sha(pin["sha256"])
    output = sha(packet.get("supplied_sha256"))
    screen = packet.get("texture_registration")
    measurement = packet.get("measurement")
    for item in (screen, measurement):
        if (not isinstance(item, dict) or sha(item.get("source_sha256")) != source
                or sha(item.get("supplied_sha256")) != output):
            raise ValueError("Source or output binding mismatch")
    if type(screen.get("tolerance_rgb_levels")) is not int or screen["tolerance_rgb_levels"] != 2:
        raise ValueError("Registered RGB tolerance required")
    result = analyze(screen)
    if result["status"] != "measured":
        raise ValueError("Spatial measurement is unresolved")
    if packet.get("texture_attribution") not in (None, result):
        raise ValueError("Attribution disagrees with spatial measurement")
    count = result["counts"].get(mechanism, 0)
    if not count:
        raise ValueError("No sampled finding for this mechanism")
    groups = [r for r in result["groups"] if r["category"] == mechanism]
    tolerance = result["tolerance_rgb_levels"]
    lines = [
        f"# APP texture {mechanism} finding — local draft",
        "",
        "## Run identity",
        "- Service job, build, timestamp and environment: verify and add manually.",
        f"- Source case: {case} ({STRESS_SOURCES[case]})",
        f"- Input SHA-256: {source}",
        f"- Result SHA-256: {output}",
        "",
        "## Reproduction",
        "1. Verify the authorized source and recorded output hashes.",
        "2. Record the actual APP build, operation, settings and device before reproducing.",
        f"3. Compare the returned GLB using the registered {tolerance}-level RGB screen.",
        f"   `python -m scripts.build_app_return_evidence {case} RETURNED.glb "
        f"--tolerance {tolerance} --texture-attribution`",
        "",
        "## Expected and observed",
        "Expected: sampled spatial texture should retain the source appearance within the stated screen.",
        f"Local observation: {count}/289 probes have a {mechanism} attribution above the total RGB screen.",
        "Attribution depends on the supplied image and UVs. It does not establish a product defect.",
        "Reproduction frequency and service behavior: unverified.",
        "",
        "## Sampled regions",
    ]
    for row in groups[:3]:
        lines.append(f"- {row['probes']} probes, X {row['x_range_m']} m, Y {row['y_range_m']} m, "
                     f"peak RGB error {row['peak_total_error']:.3f}.")
    lines.extend(["", "## Evidence",
                  "- Attach only authorized synthetic files and redacted screenshots.",
                  "- Optimizer log: service-managed; receipt unverified.",
                  "- Verify service provenance and reproduce before manually submitting."])
    return dict(schema="daedalus.app_texture_issue_draft.v1", status="local_draft",
                mechanism=mechanism, source_sha256=source, supplied_sha256=output,
                affected_probes=count, markdown="\n".join(lines) + "\n",
                service_issue_verified=False, submission_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet", type=Path)
    p.add_argument("--mechanism", required=True, choices=MECHANISMS)
    args = p.parse_args()
    print(json.dumps(draft(json.loads(args.packet.read_text()), args.mechanism), indent=2))
