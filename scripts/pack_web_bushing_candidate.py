"""Compact the registered local bushing candidate without changing scene payloads."""
import argparse
import copy
import json
from pathlib import Path

from scripts import choose_web_bushing_resolution as choose
from scripts.prepare_animated_slide import encode, parse


def compact(blob, original):
    doc, data = parse(blob)
    source, _ = parse(original)
    allowed = {"scene", "scenes", "asset", "accessors", "meshes", "images", "textures",
               "materials", "nodes", "buffers", "bufferViews", "animations"}
    if set(doc) - allowed or len(doc["buffers"]) != 1 or "uri" in doc["buffers"][0]:
        raise ValueError("Unsupported GLB layout")

    def check(value):
        if isinstance(value, dict):
            if "extensions" in value or "sparse" in value:
                raise ValueError("Extensions and sparse accessors are unsupported")
            for item in value.values():
                check(item)
        elif isinstance(value, list):
            for item in value:
                check(item)
    check(doc)
    node, = [n for n in source["nodes"] if n.get("name") == choose.bore.NODE]
    mesh_id = node["mesh"]
    old = source["meshes"][mesh_id]["primitives"][0]["attributes"]["POSITION"]
    new = doc["meshes"][mesh_id]["primitives"][0]["attributes"]["POSITION"]
    refs = [(i, p) for i, mesh in enumerate(doc["meshes"]) for p in mesh["primitives"]
            if old in p["attributes"].values() or old == p.get("indices")]
    if refs or old == new:
        raise ValueError("Original position accessor is still in use")
    for animation in doc.get("animations", []):
        if any(old in (s["input"], s["output"]) for s in animation["samplers"]):
            raise ValueError("Original position accessor is animated")
    if any("targets" in p for m in doc["meshes"] for p in m["primitives"]):
        raise ValueError("Morph targets are unsupported")
    doc["accessors"][old] = copy.deepcopy(doc["accessors"][new])

    def payload(view):
        if view["buffer"] != 0:
            raise ValueError("Unexpected buffer")
        start, size = view.get("byteOffset", 0), view["byteLength"]
        if start < 0 or size < 0 or start + size > len(data):
            raise ValueError("Invalid buffer view")
        return data[start:start + size]

    owners = doc["accessors"] + doc.get("images", [])
    if any("uri" in image for image in doc.get("images", [])):
        raise ValueError("External images are unsupported")
    used = sorted({item["bufferView"] for item in owners if "bufferView" in item})
    mapping, views, out = {}, [], bytearray()
    for i in used:
        view = doc["bufferViews"][i]
        chunk = payload(view)
        out.extend(bytes(-len(out) % 4))
        mapping[i] = len(views)
        views.append(dict(view, byteOffset=len(out)))
        out.extend(chunk)
    for item in owners:
        if "bufferView" in item:
            item["bufferView"] = mapping[item["bufferView"]]
    doc["bufferViews"] = views
    doc["buffers"][0]["byteLength"] = len(out)
    return encode(doc, bytes(out))


def audit():
    source, manifest = choose.export.candidate()
    decision = choose.audit()
    grid = decision["selected_grid_m"]
    if grid is None:
        raise ValueError("No eligible resolution")
    selected = choose.clustered(source, grid)
    row, = [r for r in decision["options"] if r["grid_m"] == grid]
    if choose.export.spacing.digest(selected) != row["sha256"]:
        raise ValueError("Selection changed")
    packed = compact(selected, source)
    before, after = choose.bore.audit(selected), choose.bore.audit(packed)
    if {k: v for k, v in before.items() if k != "supplied_sha256"} != {
            k: v for k, v in after.items() if k != "supplied_sha256"}:
        raise ValueError("Bore audit changed during packing")
    return dict(schema="daedalus.web_bushing_pack.v1", source_sha256=manifest["glb_sha256"],
                selected_sha256=row["sha256"], packed_sha256=choose.export.spacing.digest(packed),
                grid_m=grid, source_bytes=len(source), selected_bytes=len(selected),
                packed_bytes=len(packed), bytes_saved_vs_source=len(source)-len(packed),
                bore_audit_unchanged=True, service_result=None, credit_quote=None,
                scope="Local GLB packing and sampled bore screen only. No service processing or upload.")


def export_selected(directory):
    record = audit()
    source, _ = choose.export.candidate()
    packed = compact(choose.clustered(source, record["grid_m"]), source)
    if choose.export.spacing.digest(packed) != record["packed_sha256"]:
        raise ValueError("Packed output changed")
    directory = Path(directory)
    glb, receipt = directory / "bushing-packed.glb", directory / "packing-receipt.json"
    if glb.exists() or receipt.exists():
        raise FileExistsError("Output already exists")
    directory.mkdir(parents=True, exist_ok=True)
    with glb.open("xb") as f:
        f.write(packed)
    with receipt.open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(export_selected(args.output_dir) if args.output_dir else audit(), indent=2, allow_nan=False))
