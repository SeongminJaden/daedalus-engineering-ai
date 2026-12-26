"""Measure a local rail-offset control for the animated workcell."""
import json

from scripts import audit_web_capture_return as capture
from scripts import audit_web_workcell_static_clearance as clearance
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build
from scripts.preflight_web_workcell_motion import digest, pinned


def offset_rail(source, offset_m=.002):
    if offset_m != .002:
        raise ValueError("Only the registered 2 mm control is supported")
    doc, binary = parse(source)
    indices = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == "rail-0"]
    if len(indices) != 1:
        raise ValueError("Ambiguous rail")
    i = indices[0]
    node = doc["nodes"][i]
    if (i not in doc["scenes"][doc.get("scene", 0)]["nodes"]
            or any(i in n.get("children", []) for n in doc["nodes"])
            or any(k in node for k in ("matrix", "rotation", "scale", "translation"))
            or any(c["target"].get("node") == i for a in doc.get("animations", []) for c in a["channels"])):
        raise ValueError("Expected a fixed identity rail root")
    node["translation"] = [0, 0, offset_m]
    return encode(doc, binary)


def audit():
    source, _ = build()
    shifted = offset_rail(source)
    baseline = pinned("web-workcell-static-clearance-v1.json")
    if baseline["source_sha256"] != digest(source):
        raise ValueError("Unmatched clearance source")
    measured = clearance.audit(shifted, times=(.25, .75))
    if measured["status"] != "measured":
        raise ValueError("Unresolved rail-offset clearance")
    reference = {(r["time_s"], r["node"]): r for r in baseline["rows"]}
    rows = []
    for r in measured["rows"]:
        a = reference[r["time_s"], r["node"]]
        rows.append(dict(time_s=r["time_s"], node=r["node"],
                         source_gap_mm=a["source_gap_mm"], shifted_gap_mm=r["gap_mm"],
                         source_fixed_node=a["source_fixed_node"], shifted_fixed_node=r["fixed_node"]))
    camera = capture.compare(shifted, times=(.4375, .5))
    if camera["status"] != "measured":
        raise ValueError("Unresolved camera control")
    return dict(schema="daedalus.web_rail_offset_control.v1", source_sha256=digest(source),
                supplied_sha256=digest(shifted), offset_z_m=.002, clearance=rows,
                camera_rows=camera["rows"], camera_lost_times_s=camera["lost_times_s"],
                camera_added_times_s=camera["added_times_s"], service_result=None,
                scope="Diagnostic source modification only. Sampled pin-to-static surface gaps and "
                      "source-projected camera rays. Rail-to-other-part contact, solid containment, "
                      "continuous clearance and service behavior remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
