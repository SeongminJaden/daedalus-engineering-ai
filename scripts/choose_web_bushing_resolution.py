"""Choose a local bushing clustering resolution under a sampled bore-fit constraint."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import audit_web_bushing_bore as bore
from scripts import export_web_channel_candidate as export
from scripts.prepare_animated_slide import encode, parse

GRID_M = (0.00025, 0.0005, 0.001, 0.002)


def clustered(blob, grid, node_name=None):
    if grid not in GRID_M:
        raise ValueError("Unregistered cluster grid")
    doc, binary = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == (bore.NODE if node_name is None else node_name)]
    mesh = doc["meshes"][node["mesh"]]
    primitive, = mesh["primitives"]
    attrs = primitive["attributes"]
    if set(attrs) != {"POSITION", "COLOR_0"} or primitive.get("mode", 4) != 4:
        raise ValueError("Unexpected bushing attributes")
    ids = [attrs["POSITION"], attrs["COLOR_0"], primitive["indices"]]
    def layout(index, component, kind, dtype, width):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        if (a["componentType"] != component or a["type"] != kind or "sparse" in a
                or v["buffer"] != 0 or "byteStride" in v or a.get("byteOffset", 0) != 0):
            raise ValueError("Unsupported accessor layout")
        count = a["count"] * width
        arr = np.frombuffer(binary, dtype=dtype, count=count, offset=v.get("byteOffset", 0)).copy()
        if arr.nbytes > v["byteLength"]:
            raise ValueError("Accessor exceeds its view")
        return arr.reshape(-1, width), v

    positions, pv = layout(ids[0], 5126, "VEC3", "<f4", 3)
    colors, cv = layout(ids[1], 5121, "VEC4", "u1", 4)
    indices, iv = layout(ids[2], 5125, "SCALAR", "<u4", 1)
    if not np.all(colors == colors[0]) or len(colors) != len(positions):
        raise ValueError("Expected uniform registered vertex color")
    faces = indices.reshape(-1, 3)
    if faces.max() >= len(positions):
        raise ValueError("Invalid triangle indices")
    cells = np.rint((positions.astype(float)-positions.min(axis=0))/grid).astype(np.int64)
    _, inverse = np.unique(cells, axis=0, return_inverse=True)
    n = int(inverse.max()) + 1
    centers = np.zeros((n, 3), float)
    np.add.at(centers, inverse, positions)
    centers /= np.bincount(inverse)[:, None]
    centers = centers.astype("<f4")
    faces = inverse[faces]
    valid = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 2] != faces[:, 0])
    faces = faces[valid]
    area = np.linalg.norm(np.cross(centers[faces[:, 1]]-centers[faces[:, 0]],
                                   centers[faces[:, 2]]-centers[faces[:, 0]]), axis=1)
    faces = faces[area > 1e-12]
    if not len(faces):
        raise ValueError("Clustering removed all triangles")
    out_colors = np.tile(colors[0], (n, 1))
    arrays = (centers, out_colors, faces.astype("<u4").reshape(-1))
    # Other bushings share index and color accessors. Append private data.
    # The target mesh must also be private to the named node.
    if sum(n.get("mesh") == node["mesh"] for n in doc["nodes"]) != 1:
        raise ValueError("Shared mesh cannot be modified")
    raw = bytearray(binary)
    new_ids = []
    for old_index, array in zip(ids, arrays, strict=True):
        raw.extend(bytes(-len(raw) % 4))
        view_id = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=array.nbytes))
        old = doc["accessors"][old_index]
        accessor = {k: v for k, v in old.items() if k not in ("bufferView", "byteOffset", "min", "max", "count")}
        accessor.update(bufferView=view_id, count=len(array))
        values = array.reshape(len(array), -1)
        if "min" in old:
            accessor["min"] = values.min(axis=0).tolist()
        if "max" in old:
            accessor["max"] = values.max(axis=0).tolist()
        new_ids.append(len(doc["accessors"]))
        doc["accessors"].append(accessor)
        raw.extend(array.tobytes())
    primitive["attributes"] = dict(POSITION=new_ids[0], COLOR_0=new_ids[1])
    primitive["indices"] = new_ids[2]
    doc["buffers"][0]["byteLength"] = len(raw)
    return encode(doc, bytes(raw))


def audit():
    source, manifest = export.candidate()
    rows = []
    for grid in GRID_M:
        blob = clustered(source, grid)
        result = bore.audit(blob)
        a, b = result["reference_topology"], result["supplied_topology"]
        same = all(a[k] == b[k] for k in ("components", "boundary_edges", "nonmanifold_edges", "degenerate_triangles"))
        rows.append(dict(grid_m=grid, sha256=export.spacing.digest(blob), bytes=len(blob), triangles=b["triangles"],
                         topology_preserved=same, max_radial_error_mm=result["max_radial_error_mm"],
                         min_clearance_mm=result["minimum_sampled_clearance_mm"],
                         eligible=same and result["status"] == "within_screen"))
    eligible = [r for r in rows if r["eligible"]]
    selected = min(eligible, key=lambda r: r["triangles"])["grid_m"] if eligible else None
    return dict(schema="daedalus.web_bushing_resolution.v1", source_sha256=manifest["glb_sha256"], source_bytes=len(source),
                options=rows, selected_grid_m=selected,
                scope="Local vertex clustering of one named bushing. Original shared buffer slots are retained, "
                      "so file size is not a compression result. Other nodes, service output and insertion "
                      "between sampled rays are not assessed.")


def export_selected(directory):
    decision = audit()
    grid = decision["selected_grid_m"]
    if grid is None:
        raise ValueError("No eligible resolution")
    source, manifest = export.candidate()
    blob = clustered(source, grid)
    selected, = [r for r in decision["options"] if r["grid_m"] == grid]
    if export.spacing.digest(blob) != selected["sha256"]:
        raise ValueError("Selected output changed")
    a, ab = parse(source)
    b, bb = parse(blob)
    target, = [n["mesh"] for n in a["nodes"] if n.get("name") == bore.NODE]
    if (a["nodes"] != b["nodes"] or a.get("animations") != b.get("animations")
            or ab != bb[:len(ab)] or any(x != y for i, (x, y) in
                enumerate(zip(a["meshes"], b["meshes"], strict=True)) if i != target)):
        raise ValueError("Unrelated scene data changed")
    directory = Path(directory)
    glb, receipt = directory / "bushing-resolution.glb", directory / "source-manifest.json"
    if glb.exists() or receipt.exists():
        raise FileExistsError("Candidate or manifest already exists")
    directory.mkdir(parents=True, exist_ok=True)
    with glb.open("xb") as f:
        f.write(blob)
    record = dict(source_sha256=manifest["glb_sha256"], selected=selected, bytes=len(blob),
                  service_result=None, credit_quote=None,
                  scope="Local candidate only. Original unused buffer data remains in the GLB.")
    with receipt.open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(export_selected(args.output_dir) if args.output_dir else audit(), indent=2, allow_nan=False))
