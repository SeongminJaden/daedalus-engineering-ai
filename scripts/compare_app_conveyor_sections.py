"""Compare a supplied GLB to pinned conveyor source sections. No service access."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile

from scripts.evaluate_app_louver import section
from scripts.plan_app_input_controls import read_pinned

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
SECTIONS = (0.05, 0.20, 0.35)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def source_bytes(name="conveyor-8.glb"):
    if name not in ("conveyor-4.glb", "conveyor-8.glb", "conveyor-16.glb"):
        raise ValueError("Unknown conveyor source")
    row = next(r for r in read_pinned("app-input-limits-v1.json")["cases"] if r["file"] == name)
    with zipfile.ZipFile(ROOT / "app-workcell-001.zip") as archive:
        blob = archive.read(name)
    if row["status"] != "verified" or digest(blob) != row["sha256"]:
        raise ValueError("Conveyor source digest mismatch")
    return blob


def measure(blob, y):
    result = section(blob, y)
    spans = result["projected_intervals_m"]
    return dict(count=len(spans), intervals_m=spans, top_z_m=result["top_z_m"],
                gaps_m=[b[0] - a[1] for a, b in zip(spans, spans[1:])])


def compare(output, tolerance_mm, source_name="conveyor-8.glb"):
    if not math.isfinite(tolerance_mm) or tolerance_mm <= 0:
        raise ValueError("Positive finite tolerance required")
    source = source_bytes(source_name)
    rows = []
    for y in SECTIONS:
        ref, got = measure(source, y), measure(output, y)
        # Equal counts permit spatial ordering only, not persistent roller identity.
        paired = ref["count"] == got["count"] and ref["count"] > 0
        edge_error = gap_error = top_error = None
        if paired:
            edge_error = 1000 * max(abs(a-b) for rs, gs in zip(ref["intervals_m"], got["intervals_m"])
                                    for a, b in zip(rs, gs))
            gap_error = 1000 * max((abs(a-b) for a, b in zip(ref["gaps_m"], got["gaps_m"])), default=0)
            top_error = 1000 * max(abs(a-b) for a, b in zip(ref["top_z_m"], got["top_z_m"]))
        passed = bool(paired and max(edge_error, gap_error, top_error) <= tolerance_mm)
        rows.append(dict(y_m=y, source=ref, returned=got, spatially_paired=paired,
                         max_edge_error_mm=edge_error, max_gap_error_mm=gap_error,
                         max_top_error_mm=top_error, passes_section_screen=passed))
    return dict(schema="daedalus.app_conveyor_sections.v1", source_sha256=digest(source),
                supplied_sha256=digest(output), tolerance_mm=tolerance_mm, sections=rows,
                passes_section_screen=all(r["passes_section_screen"] for r in rows),
                scope="Local section screen only. No service provenance, full surface or motion qualification.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Locally supplied GLB")
    parser.add_argument("--tolerance-mm", type=float, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.output.read_bytes(), args.tolerance_mm), indent=2))
