"""Build a local evidence packet for one supplied animated workcell return."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from scripts import audit_complex_workcell_motion_return as motion
from scripts import audit_web_pin_envelopes as envelopes
from scripts import audit_web_pin_timing as timing
from scripts import audit_workcell_topology as topology
from scripts import compare_workcell_bore_returns as bores


def packet(blob, motion_tolerance_mm, bore_tolerance_um, lift_visibility=False, capture=False, joint_visibility=False, pin_pair_sweep=False, static_clearance=False, static_sweep=False, adaptive_clearance=False, motion_contract=False):
    if motion_tolerance_mm < 0 or not math.isfinite(motion_tolerance_mm):
        raise ValueError("Expected finite nonnegative motion tolerance")
    m = motion.audit(blob)
    e = envelopes.compare(blob, motion_tolerance_mm)
    b = bores.compare(blob, bore_tolerance_um)
    t = topology.compare(blob)
    tracks = {}
    for name, row in m["tracks"].items():
        error = row["max_error_mm"]
        tracks[name] = dict(**row, within_screen=error is not None and error <= motion_tolerance_mm)
    result = dict(schema="daedalus.web_motion_evidence.v1",
                supplied_sha256=hashlib.sha256(blob).hexdigest(), supplied_bytes=len(blob),
                source_motion_sha256=m["source_sha256"], source_geometry_sha256=b["source_sha256"],
                tolerances=dict(motion_mm=motion_tolerance_mm, bore_um=bore_tolerance_um),
                tracks=tracks, pin_envelopes=e["pins"], pin_timing=timing.events(blob, .015), bore_sections=b["rows"],
                topology=dict(source_nodes=t["source_nodes"], supplied_nodes=t["candidate_nodes"],
                              missing_nodes=t["missing_nodes"], added_nodes=t["added_nodes"],
                              changed_nodes=t["changed_nodes"], weld_grid_m=t["weld_grid_m"]),
                service_provenance=None, elapsed_seconds=None, credit_debit=None,
                scope="Local supplied-file measurements only. Verify job receipt, settings and runtime separately. "
                      "Topology changes require review; no continuous clearance or rendered visibility certification.")
    if motion_contract:
        from scripts.audit_web_motion_contract import compare
        contract = compare(blob)
        if (contract["source_sha256"] != m["source_sha256"]
                or contract["supplied_sha256"] != result["supplied_sha256"]):
            raise ValueError("Motion contract asset mismatch")
        result["motion_contract"] = contract
    if lift_visibility:
        from scripts.audit_web_lift_visibility import compare
        result["lift_visibility"] = compare(blob)
    if capture:
        from scripts.audit_web_capture_return import compare
        result["capture"] = compare(blob)
    if joint_visibility:
        from scripts.audit_web_joint_visibility import audit
        result["joint_visibility"] = audit(blob)
    if pin_pair_sweep:
        from scripts.compare_web_pin_pair_sweep import compare
        result["pin_pair_sweep"] = compare(blob)
    if static_clearance:
        from scripts.audit_web_workcell_static_clearance import compare
        result["static_clearance"] = compare(blob)
    if static_sweep:
        from scripts.bound_web_workcell_static_sweep import compare
        result["static_sweep"] = compare(blob)
    if adaptive_clearance:
        from scripts.adaptive_web_clearance_intervals import compare
        result["adaptive_clearance"] = compare(blob)
    return result



if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("--motion-tolerance-mm", required=True, type=float)
    p.add_argument("--bore-tolerance-um", required=True, type=float)
    p.add_argument("--lift-visibility", action="store_true", help="Include slower sampled camera-ray audit")
    p.add_argument("--capture", action="store_true", help="Include the two-pin camera capture screen")
    p.add_argument("--joint-visibility", action="store_true", help="Include simultaneous moving-target visibility")
    p.add_argument("--pin-pair-sweep", action="store_true", help="Include moving-pin surface bounds")
    p.add_argument("--static-clearance", action="store_true", help="Sample pin clearance against the full static scene")
    p.add_argument("--static-sweep", action="store_true", help="Bound clearance between linear pin keyframes")
    p.add_argument("--adaptive-clearance", action="store_true", help="Refine inconclusive clearance intervals")
    p.add_argument("--motion-contract", action="store_true", help="Check animation channel inventory")
    args = p.parse_args()
    print(json.dumps(packet(args.candidate.read_bytes(), args.motion_tolerance_mm,
                            args.bore_tolerance_um, args.lift_visibility, args.capture, args.joint_visibility, args.pin_pair_sweep, args.static_clearance, args.static_sweep, args.adaptive_clearance, args.motion_contract), indent=2, allow_nan=False))
