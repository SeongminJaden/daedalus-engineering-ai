"""Combine bounded bushing geometry and material screens for a local GLB."""
import argparse
import json
import math
import struct
from pathlib import Path

from scripts import preflight_app_input_limits as app
from scripts import review_workcell_bore_sections as bore
from scripts import review_workcell_material_surface as surface
from scripts import review_workcell_surface_topology as topology
from scripts import review_workcell_texture_witness as texture

CLEARANCE_DELTA_UM = .5
AREA_RELATIVE = 1e-4
BOUNDARY_DELTA_M = 1e-6


def decide(surface_report, topology_report, bore_report, texture_report):
    failures, unknown = [], []
    expected = set(surface.material.texture.bank.NAMES[:12])
    if any(set(report["nodes"]) != expected for report in
           (surface_report, topology_report, bore_report, texture_report)):
        return dict(status="unresolved", failures=[], unknown=["Incomplete bushing roster"])
    for name, directions in surface_report["nodes"].items():
        for direction in ("source_to_candidate", "candidate_to_source"):
            r = directions[direction]
            if r["probes"] <= 0:
                unknown.append(f"{name}: empty {direction} probes")
                continue
            if r["oriented_matches"] < r["probes"]:
                failures.append(f"{name}: {direction} surface mismatch")
        r = directions["source_to_candidate"]
        if r["scored"] != r["probes"]:
            unknown.append(f"{name}: incomplete material probes")
        error = r["max_absolute_error"]
        if error is not None and any(not math.isfinite(x) or x > 1/255+1e-12 for x in error):
            failures.append(f"{name}: sampled material error")
    for name, r in topology_report["nodes"].items():
        if r["invariant_changes"]:
            failures.append(f"{name}: topology changed")
        area = r["source"]["surface_area_m2"]
        if area <= 0:
            unknown.append(f"{name}: zero source area")
        elif abs(r["area_change_m2"])/area > AREA_RELATIVE:
            failures.append(f"{name}: area changed")
        if abs(r["boundary_length_change_m"]) > BOUNDARY_DELTA_M:
            failures.append(f"{name}: boundary length changed")
    for name, rows in bore_report["nodes"].items():
        if len(rows) != len(bore.DEPTHS) or [r["source"]["depth_fraction"] for r in rows] != list(bore.DEPTHS):
            unknown.append(f"{name}: incomplete bore sections")
            continue
        for row in rows:
            if row["difference_um"] is None:
                unknown.append(f"{name}: unresolved bore section")
            elif row["candidate"]["clearance_um"] <= 0 or abs(row["difference_um"]) > CLEARANCE_DELTA_UM:
                failures.append(f"{name}: bore clearance")
    for name, r in texture_report["nodes"].items():
        if r["status"] == "measured":
            if any(r["changed_channels"]):
                failures.append(f"{name}: texture witness")
        elif r["status"] != "no_mapped_witness":
            unknown.append(f"{name}: unresolved texture witness")
        elif r["changed_texels"]:
            unknown.append(f"{name}: changed texels without mapped witness")
    return dict(status="fail" if failures else "unresolved" if unknown else "pass_sampled",
                failures=sorted(set(failures)), unknown=sorted(set(unknown)))


def review(source, candidate):
    if len(candidate) > 256*1024*1024:
        raise ValueError("Candidate exceeds local size limit")
    try:
        limits = app.audit(candidate)
        reports = dict(surface=surface.review(source, candidate), topology=topology.compare(source, candidate),
                       bore=bore.compare(source, candidate), texture=texture.review(source, candidate))
    except (ValueError, KeyError, IndexError, TypeError, OSError, struct.error) as exc:
        return dict(schema="daedalus.workcell_bushing_acceptance.v1",
                    source_sha256=surface.material.digest(source), candidate_sha256=surface.material.digest(candidate),
                    decision=dict(status="unresolved", failures=[], unknown=[str(exc)]),
                    scope="Unsupported or incomplete candidate. No acceptance decision was established.")
    if any(r["source_sha256"] != surface.material.digest(source) or
           r["candidate_sha256"] != surface.material.digest(candidate) for r in reports.values()):
        raise ValueError("Mismatched review identities")
    return dict(schema="daedalus.workcell_bushing_acceptance.v1", source_sha256=surface.material.digest(source),
                candidate_sha256=surface.material.digest(candidate), decision=decide(*reports.values()),
                app_input={k: limits[k] for k in ("triangle_instances", "conservative_pixels",
                                                   "within_conservative_limits")},
                scope="Local sampled checks on twelve named bushings only. APP input limits are informational. "
                      "No service provenance, full-scene, motion, hardware or continuous clearance certification.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    if args.candidate.stat().st_size > 256*1024*1024:
        p.error("GLB exceeds local size limit")
    source, _ = surface.material.build()
    print(json.dumps(review(source, args.candidate.read_bytes()), indent=2, allow_nan=False))
