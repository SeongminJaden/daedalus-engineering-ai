"""Screen the synthetic gate's hinge axis against its pivot bounds."""
import io
import json
import struct

import numpy as np
import trimesh

from scripts import review_workcell_gate_return as gate
from scripts.prepare_animated_slide import parse, encode

PLACEMENT_TOL_MM = .1


def hinge(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local limit")
    doc, _ = parse(blob)
    if (doc.get("extensionsRequired") or len(doc.get("buffers", [])) != 1
            or any("uri" in item for item in doc["buffers"] + doc.get("images", []))):
        raise ValueError("External resources or required extensions are unsupported")
    index, = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == "transfer-pivot"]
    node = doc["nodes"][index]
    if (index not in doc["scenes"][doc.get("scene", 0)]["nodes"]
            or any(index in n.get("children", []) for n in doc["nodes"])
            or any(k in node for k in ("matrix", "rotation", "scale", "skin", "weights"))
            or any(c.get("target", {}).get("node") == index for clip in doc.get("animations", [])
                   for c in clip.get("channels", []))):
        raise ValueError("Expected a static axis-aligned pivot root")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    transform, name = scene.graph["transfer-pivot"]
    if not np.allclose(transform[:3,:3], np.eye(3), atol=1e-9, rtol=0):
        raise ValueError("Unsupported pivot transform")
    bounds = np.asarray(scene.geometry[name].bounds) + transform[:3,3]
    origin = gate.read_scene(blob)["transfer-gate"]["translation"]
    if not np.isfinite(bounds).all() or not np.isfinite(origin).all() or np.any(bounds[1] <= bounds[0]):
        raise ValueError("Invalid hinge bounds")
    return bounds, origin


def measure(candidate):
    source = gate.source_blob()
    result = dict(schema="daedalus.gate_hinge_screen.v1", source_sha256=gate.sha(source),
                  output_sha256=gate.sha(candidate))
    try:
        ref, origin_ref = hinge(source)
        bounds, origin = hinge(candidate)
        margins = np.minimum(origin-bounds[0], bounds[1]-origin)*1000
        placement = max(float(np.max(np.abs(bounds-ref))), float(np.max(np.abs(origin-origin_ref))))*1000
        inside = bool(np.all(margins >= 0))
        result.update(status="measured", axis_face_margins_mm=margins.tolist(),
                      axis_inside_pivot_bounds=inside, placement_error_mm=placement,
                      placement_tolerance_mm=PLACEMENT_TOL_MM,
                      passes=inside and placement <= PLACEMENT_TOL_MM,
                      scope="Gate origin and world-axis pivot bounds only. Bounds overlap is necessary "
                            "for this proxy, not proof of a working bearing or contact.")
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error) as exc:
        result.update(status="unresolved", passes=False, reason=str(exc))
    return result


def shifted_control(move_pivot=False):
    doc, binary = parse(gate.source_blob())
    names = ["transfer-gate"] + (["transfer-pivot"] if move_pivot else [])
    for name in names:
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        node["translation"][0] += .03
    return encode(doc, binary)


def controls():
    return dict(schema="daedalus.gate_hinge_controls.v1", synthetic=True,
                identity=measure(gate.source_blob()), detached=measure(shifted_control()),
                shifted_assembly=measure(shifted_control(True)))


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2, allow_nan=False))
