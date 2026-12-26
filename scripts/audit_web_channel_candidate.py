"""Audit one local WEB return against the selected placement, not the original scene."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import glb_resource_inventory as resources
from scripts import audit_web_capture_return as capture
from scripts import audit_web_workcell_static_clearance as clearance
from scripts import audit_workcell_topology as topology
from scripts import export_web_channel_candidate as export
from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_web_motion_contract import inspect
from scripts.audit_web_single_pin_channel import drop_channel
from scripts.screen_web_channel_capture_window import TIMES
from scripts.prepare_animated_slide import encode, parse

MOTION_TOLERANCE_MM = .1
MIN_GAP_MM = 1.5


def motion(reference, supplied):
    expected, actual = tracks(reference), tracks(supplied)
    rows = {}
    for name, ref in expected.items():
        got = actual[name]
        if ref is None or got is None:
            rows[name] = dict(status="unresolved", max_error_mm=None)
            continue
        times = sorted({0., 1., *(float(t) for t in ref[1] if 0 <= t <= 1),
                        *(float(t) for t in got[1] if 0 <= t <= 1)})
        def sample(track):
            return np.column_stack([np.interp(times, track[1], track[2][:, i]) for i in range(3)])
        errors = np.linalg.norm(sample(ref)-sample(got), axis=1)*1000
        worst = int(np.argmax(errors))
        rows[name] = dict(status="within_screen" if errors[worst] <= MOTION_TOLERANCE_MM else "outside_screen",
                          channel=got[0], max_error_mm=float(errors[worst]), worst_time_s=times[worst])
    return rows


def displaced_rail(blob):
    doc, binary = parse(blob)
    rail, = [n for n in doc["nodes"] if n.get("name") == "rail-0"]
    if rail.get("translation") != [0, 0, .004]:
        raise ValueError("Unexpected rail placement")
    rail["translation"] = [0, 0, .002]
    return encode(doc, binary)


def gap_screen(rows):
    if not rows or any(r["status"] != "measured" for r in rows):
        return dict(status="unresolved", minimum_mm=None)
    minimum = min(r["gap_mm"] for r in rows)
    return dict(status="within_screen" if minimum >= MIN_GAP_MM else "outside_screen", minimum_mm=minimum)


def audit(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size budget")
    reference, manifest = export.candidate()
    digest = export.spacing.digest
    contract = inspect(blob)
    try:
        motion_rows = motion(reference, blob)
    except ValueError as exc:
        return dict(schema="daedalus.web_channel_candidate_audit.v1",
                    reference_sha256=manifest["glb_sha256"], supplied_sha256=digest(blob),
                    contract=contract, status="unresolved_motion", reason=str(exc))
    result = dict(schema="daedalus.web_channel_candidate_audit.v1",
                  reference_sha256=manifest["glb_sha256"], supplied_sha256=digest(blob),
                  motion_tolerance_mm=MOTION_TOLERANCE_MM, contract=contract, motion=motion_rows,
                  local_resources=resources.compare(reference, blob),
                  scope="Local comparison to the selected synthetic input. Sampled surface gaps and "
                        "source-projected rays do not establish continuous clearance or rendered detection.")
    if contract["status"] != "within_contract":
        return dict(result, status="unresolved_contract")
    a, b = topology.inspect(reference), topology.inspect(blob)
    fields = ("components", "boundary_edges", "nonmanifold_edges", "degenerate_triangles")
    changes = [n for n in sorted(a.keys() & b.keys()) if any(a[n][k] != b[n][k] for k in fields)]
    result["topology"] = dict(missing_nodes=sorted(a.keys()-b.keys()), added_nodes=sorted(b.keys()-a.keys()),
                              changed_nodes=changes)
    ref_gap, got_gap = (clearance.audit(x, (.25, .75)) for x in (reference, blob))
    if ref_gap["status"] == got_gap["status"] == "measured":
        result["clearance_screen"] = gap_screen(got_gap["rows"])
        result["clearance"] = [dict(time_s=y["time_s"], node=y["node"],
            reference_mm=x["gap_mm"], supplied_mm=y["gap_mm"])
            for x, y in zip(ref_gap["rows"], got_gap["rows"], strict=True)
            if (x["time_s"], x["node"]) == (y["time_s"], y["node"])]
        if len(result["clearance"]) != len(ref_gap["rows"]):
            raise ValueError("Clearance roster mismatch")
    else:
        result["clearance"] = None
        result["clearance_screen"] = dict(status="unresolved", minimum_mm=None)
    camera = capture.compare(blob, TIMES, reference=reference)
    result["camera"] = dict(status=camera["status"], lost_ready_times_s=camera.get("lost_times_s"),
                            added_ready_times_s=camera.get("added_times_s"))
    result["status"] = "measured"
    return result


def controls():
    ref, _ = export.candidate()
    dropped = drop_channel(ref, "pin-01-0")
    original, _ = export.spacing.build()
    shifted = displaced_rail(ref)
    rail_gap = clearance.audit(shifted, (.25, .75))
    return dict(schema="daedalus.web_channel_candidate_controls.v1", identity=audit(ref),
                dropped_contract=inspect(dropped), dropped_motion=motion(ref, dropped),
                displaced_rail_contract=inspect(shifted), displaced_rail_motion=motion(ref, shifted),
                displaced_rail_clearance=gap_screen(rail_gap.get("rows", [])),
                original_motion=motion(ref, original))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
