"""Screen one local WEB return against the packed workcell and its bore."""
import argparse
import json
from pathlib import Path

from scripts import audit_web_channel_candidate as channel
from scripts import audit_web_bushing_bore as bore
from scripts import pack_web_bushing_candidate as pack


def reference():
    record = pack.audit()
    source, _ = pack.choose.export.candidate()
    blob = pack.compact(pack.choose.clustered(source, record["grid_m"]), source)
    if pack.choose.export.spacing.digest(blob) != record["packed_sha256"]:
        raise ValueError("Packed reference changed")
    return blob


def audit(blob):
    expected = reference()
    scene = channel.audit(blob)
    local = bore.audit(blob)
    reasons = []
    if scene["status"] != "measured":
        reasons.append("scene_unresolved")
    else:
        if any(r["status"] != "within_screen" for r in scene["motion"].values()):
            reasons.append("motion")
        if any(scene["topology"].values()):
            reasons.append("topology")
        if scene["clearance_screen"]["status"] != "within_screen":
            reasons.append("clearance")
        camera = scene["camera"]
        if camera["status"] != "measured" or camera["lost_ready_times_s"]:
            reasons.append("camera")
    if local["status"] != "within_screen":
        reasons.append("bore")
    a, b = local["reference_topology"], local["supplied_topology"]
    if any(a[k] != b[k] for k in ("components", "boundary_edges", "nonmanifold_edges", "degenerate_triangles")):
        reasons.append("bore_topology")
    return dict(schema="daedalus.web_packed_workcell_audit.v1",
                reference_sha256=pack.choose.export.spacing.digest(expected),
                supplied_sha256=local["supplied_sha256"], status="review" if reasons else "within_screen",
                reasons=reasons, scene_status=scene["status"], bore_status=local["status"],
                bore_max_error_mm=local["max_radial_error_mm"],
                bore_min_clearance_mm=local["minimum_sampled_clearance_mm"],
                scope="Local sampled screens against the registered source. Not a service receipt, "
                      "continuous insertion check or rendered camera measurement.")


def controls():
    blob = reference()
    center = bore.mesh(blob).bounds.mean(axis=0)
    return dict(schema="daedalus.web_packed_workcell_controls.v1",
                identity=audit(blob), radial_shrink=audit(bore.shrunken_control(blob, center)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
