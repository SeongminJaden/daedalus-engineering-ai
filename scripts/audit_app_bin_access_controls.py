"""Compare missing and displaced bins in a pinned local APP access fixture."""
import json
import io

import numpy as np
import trimesh

from scripts.compare_app_bin_aisles import compare, digest, source_bytes
from scripts.prepare_animated_slide import encode, parse


def change_bin(source, mode):
    doc, binary = parse(source)
    node, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == "bin-stack-0002"]
    if mode == "missing":
        doc["scenes"][doc.get("scene", 0)]["nodes"].remove(node)
    elif mode == "shifted":
        item = doc["nodes"][node]
        if any(k in item for k in ("matrix", "translation", "rotation", "scale")):
            raise ValueError("Expected identity bin transform")
        item["translation"] = [.002, 0, 0]
    else:
        raise ValueError("Unknown bin control")
    return encode(doc, binary)


def bin_bounds(blob, z=.05):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    result = {}
    for name in scene.graph.nodes_geometry:
        transform, geom = scene.graph[name]
        if not np.allclose(transform[:3, :3], np.eye(3), rtol=0, atol=1e-12):
            raise ValueError("Bin corridor requires axis-aligned boxes")
        bounds = scene.geometry[geom].bounds + transform[:3, 3]
        if bounds[0, 2] < z < bounds[1, 2]:
            result[name] = bounds[:, :2]
    return result


def corridor(source, supplied):
    """Test a fixed vertical tool path against conservative 2D bin bounds."""
    a = bin_bounds(source)
    target = "bin-stack-0002"
    box = a[target]
    neighbors = [(b[0, 0] - box[1, 0], name, b) for name, b in a.items()
                 if name != target and b[0, 0] > box[1, 0]
                 and min(b[1, 1], box[1, 1]) > max(b[0, 1], box[0, 1])]
    _, neighbor, other = min(neighbors, key=lambda row: (row[0], row[1]))
    x = (box[1, 0] + other[0, 0]) / 2
    lo, hi = max(box[0, 1], other[0, 1]), min(box[1, 1], other[1, 1])
    b = bin_bounds(supplied)
    if set(b) != set(a):
        return dict(status="review_missing_bins", path_x_m=x, y_interval_m=[lo, hi])
    distances = {}
    for name, bounds in b.items():
        dx = max(bounds[0, 0]-x, x-bounds[1, 0], 0)
        dy = max(bounds[0, 1]-hi, lo-bounds[1, 1], 0)
        distances[name] = float(np.hypot(dx, dy)*1000)
    nearest = min(distances, key=lambda n: (distances[n], n))
    return dict(status="measured", target=target, neighbor=neighbor, path_x_m=x,
                y_interval_m=[lo, hi], tool_radius_mm=4.5, nearest_node=nearest,
                minimum_envelope_distance_mm=distances[nearest],
                passes_radius_screen=distances[nearest] >= 4.5)


def audit():
    source = source_bytes()
    variants = {"identity": source, "missing": change_bin(source, "missing"),
                "shifted_2mm": change_bin(source, "shifted")}
    controls = {}
    for name, blob in variants.items():
        result = compare(blob, .1)
        if result["source_sha256"] != digest(source) or result["supplied_sha256"] != digest(blob):
            raise ValueError("Unbound bin control")
        controls[name] = dict(sha256=digest(blob), corridor=corridor(source, blob), sections=[
            dict(z_m=r["z_m"], source_count=r["source"]["count"], supplied_count=r["supplied"]["count"],
                 max_bounds_error_mm=r["max_bounds_error_mm"], status=r["status"],
                 minimum_projected_gap_mm=[
                     min(axis)*1000 if axis else None for axis in r["supplied"]["projected_axis_gaps_m"]])
            for r in result["sections"]])
    return dict(schema="daedalus.app_bin_access_controls.v1", source_sha256=digest(source),
                tolerance_mm=.1, controls=controls,
                scope="Local synthetic section bounds and projected axis gaps. A missing bin "
                      "invalidates ordered correspondence. No path planning or APP output is tested.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
