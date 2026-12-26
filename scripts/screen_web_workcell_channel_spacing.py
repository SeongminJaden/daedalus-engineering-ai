"""Test a coordinated rail and pin offset against the workcell's sampled surfaces."""
import json

import numpy as np

from scripts import audit_web_capture_return as capture
from scripts import audit_web_workcell_static_clearance as clearance
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.preflight_web_workcell_motion import digest, pinned


def variant(source, rail_z_m=.004, pin_z_m=.002):
    if (rail_z_m, pin_z_m) not in ((.002, .001), (.004, .002), (.006, .003)):
        raise ValueError("Unregistered channel offset")
    doc, binary = parse(source)
    nodes = doc["nodes"]
    rail, = [i for i,n in enumerate(nodes) if n.get("name") == "rail-0"]
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    clip, = doc["animations"]
    if (rail not in roots or any(rail in n.get("children", []) for n in nodes)
            or any(k in nodes[rail] for k in ("matrix", "rotation", "scale", "translation"))
            or any(c["target"].get("node") == rail for c in clip["channels"])):
        raise ValueError("Expected fixed identity rail")
    nodes[rail]["translation"] = [0, 0, rail_z_m]
    seen = set()
    for channel in clip["channels"]:
        idx = channel["target"].get("node")
        name = nodes[idx].get("name") if isinstance(idx, int) and 0 <= idx < len(nodes) else None
        if name not in TRACKS or channel["target"].get("path") != "translation" or name in seen:
            raise ValueError("Unexpected animation channel")
        seen.add(name)
        sampler = clip["samplers"][channel["sampler"]]
        accessor = doc["accessors"][sampler["output"]]
        view = doc["bufferViews"][accessor["bufferView"]]
        if (accessor["componentType"] != 5126 or accessor["type"] != "VEC3" or "sparse" in accessor
                or view.get("buffer", 0) != 0 or "byteStride" in view or accessor.get("normalized", False)):
            raise ValueError("Unsupported translation accessor")
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        count = accessor["count"]
        if count * 12 + accessor.get("byteOffset", 0) > view["byteLength"]:
            raise ValueError("Translation accessor exceeds buffer view")
        xyz = np.frombuffer(binary, dtype="<f4", count=count*3, offset=start).reshape(-1,3).copy()
        if not np.isfinite(xyz).all() or not np.allclose(xyz[:,2], 0):
            raise ValueError("Unexpected source translation")
        xyz[:,2] += pin_z_m
        # Append a new accessor rather than modifying potentially shared source data.
        out_view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(binary), byteLength=xyz.nbytes))
        out_accessor = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=out_view, componentType=5126, count=count, type="VEC3",
                                     min=xyz.min(axis=0).tolist(), max=xyz.max(axis=0).tolist()))
        binary += xyz.tobytes()
        # A sampler may be shared, so create a dedicated one for this channel.
        channel["sampler"] = len(clip["samplers"])
        clip["samplers"].append(dict(sampler, output=out_accessor))
    if seen != set(TRACKS):
        raise ValueError("Missing pin channel")
    doc["buffers"][0]["byteLength"] = len(binary)
    return encode(doc, binary)


def audit():
    source, _ = build()
    supplied = variant(source)
    reference = pinned("web-workcell-static-clearance-v1.json")
    if reference["source_sha256"] != digest(source):
        raise ValueError("Unmatched source clearance")
    measured = clearance.audit(supplied, times=(.25, .75))
    camera = capture.compare(supplied, times=(.4375, .5))
    if measured["status"] != "measured" or camera["status"] != "measured":
        raise ValueError("Unresolved geometry or camera")
    baseline = {(r["time_s"],r["node"]):r for r in reference["rows"]}
    rows = []
    for row in measured["rows"]:
        old = baseline[row["time_s"],row["node"]]
        rows.append(dict(time_s=row["time_s"], node=row["node"], source_gap_mm=old["source_gap_mm"],
                         supplied_gap_mm=row["gap_mm"], supplied_fixed_node=row["fixed_node"]))
    return dict(schema="daedalus.web_channel_spacing_control.v1", source_sha256=digest(source),
                supplied_sha256=digest(supplied), rail_offset_z_m=.004, pin_offset_z_m=.002,
                clearance=rows, camera=camera["rows"], lost_ready_times_s=camera["lost_times_s"],
                added_ready_times_s=camera["added_times_s"], service_result=None,
                scope="Synthetic coordinated offsets. Only sampled pin-to-static surface gaps and "
                      "projected camera rays are measured. Other part contacts, solid containment "
                      "and continuous clearance remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
