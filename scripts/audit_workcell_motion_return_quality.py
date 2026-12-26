"""Evaluate a local workcell return against separate motion and bushing gates."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts import audit_complex_workcell_motion_return as motion
from scripts import select_complex_bushing_precision as selector
from scripts import witness_complex_pin_clearance as clearance
from scripts.check_workcell_motion_precision import static_view
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import TRACKS, build

SOURCE = "complex-workcell-002.glb"
TRACK_LIMIT_MM = .1


def check_static_bushings(blob):
    """Reject animated bushing nodes or ancestors before evaluating the rest pose."""
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    doc, _ = parse(blob)
    nodes = doc["nodes"]
    bushings = {i for i, n in enumerate(nodes) if n.get("name", "").startswith("bushing-")}
    if len(bushings) != 36 or len({nodes[i]["name"] for i in bushings}) != 36:
        raise ValueError("Expected 36 uniquely named bushings")
    parents = {}
    for i, node in enumerate(nodes):
        for child in node.get("children", []):
            if child in parents:
                raise ValueError("Multiple node parents")
            parents[child] = i
    protected = set(bushings)
    for i in bushings:
        seen = set()
        while i in parents:
            if i in seen:
                raise ValueError("Cyclic scene graph")
            seen.add(i)
            i = parents[i]
            protected.add(i)
    for i in protected:
        node = nodes[i]
        if "skin" in node or node.get("extensions"):
            raise ValueError("Unsupported bushing deformation")
        if i in bushings:
            mesh = doc["meshes"][node["mesh"]]
            if "weights" in mesh or any(p.get("targets") or p.get("extensions") for p in mesh["primitives"]):
                raise ValueError("Unsupported bushing deformation")
    pins = {i for i, n in enumerate(nodes) if n.get("name") in TRACKS}
    for clip in doc.get("animations", []):
        for channel in clip["channels"]:
            target = channel["target"]
            node = target.get("node")
            if node is None or target.get("extensions"):
                raise ValueError("Unsupported animation target")
            if node in protected or (node in pins and target.get("path") != "translation"):
                raise ValueError("Animated geometry outside the supported translation tracks")
    return static_view(blob)


def audit(candidate):
    static = check_static_bushings(candidate)
    source, _ = build()
    tracks = motion.audit(candidate)["tracks"]
    measured = clearance.measure(SOURCE, static, with_camera=False)
    raw = selector.source.source_bytes(SOURCE)
    reference = selector.topology_rows(raw, [r["node"] for r in measured["nodes"]])
    actual = selector.topology_rows(static, list(reference))
    changed = sum(reference[n] != actual[n] for n in reference)
    maximum = max((r["max_metric_delta_um"] for r in measured["nodes"]
                   if r["max_metric_delta_um"] is not None), default=None)
    motion_pass = all(t["status"] == "channel_present" and t["max_error_mm"] is not None
                      and t["max_error_mm"] <= TRACK_LIMIT_MM for t in tracks.values())
    geometry_pass = (measured["changed_sign_samples"] == 0 and measured["unresolved_samples"] == 0
                     and changed == 0 and maximum is not None and maximum <= selector.MAX_DELTA_UM)
    return dict(schema="daedalus.workcell_motion_return_quality.v1",
                source_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                limits=dict(track_error_mm=TRACK_LIMIT_MM, metric_delta_um=selector.MAX_DELTA_UM),
                tracks=tracks, geometry=dict(changed_sign=measured["changed_sign_samples"],
                unresolved=measured["unresolved_samples"], topology_changed=changed, max_metric_delta_um=maximum),
                motion_pass=motion_pass, geometry_pass=geometry_pass, passed=motion_pass and geometry_pass,
                scope="Named root translation tracks and static bushing samples only. "
                      "Other geometry, materials, playback and physical contact are unverified.")


def controls():
    source, frozen = build()
    rounded12, _ = selector.quantize.quantize(source, 12)
    rounded14, _ = selector.quantize.quantize(source, 14)
    return dict(schema="daedalus.workcell_motion_return_controls.v1", cases={
        name: audit(blob) for name, blob in (("source", source), ("rounded12", rounded12),
                                             ("rounded14", rounded14), ("frozen", frozen))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", help="Local GLB; omit to run synthetic controls")
    args = parser.parse_args()
    result = audit(args.candidate.read_bytes()) if args.candidate else controls()
    print(json.dumps(result, indent=2, allow_nan=False))
