"""Measure actual GLB bytes after safe, restricted animation key compaction."""
import hashlib
import json

import numpy as np

from scripts import screen_web_keyframe_reduction as keys
from scripts.prepare_animated_slide import encode, parse

TOP = {"asset", "scene", "scenes", "nodes", "meshes", "materials", "textures", "samplers",
       "images", "accessors", "bufferViews", "buffers", "animations"}


def compact(blob):
    doc, binary = parse(blob)
    if set(doc)-TOP or len(doc["buffers"]) != 1 or doc["buffers"][0].get("uri"):
        raise ValueError("Unsupported GLB structure")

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
    accessors = set()
    for mesh in doc["meshes"]:
        for primitive in mesh["primitives"]:
            if "targets" in primitive:
                raise ValueError("Morph targets are unsupported")
            accessors.update(primitive["attributes"].values())
            if "indices" in primitive:
                accessors.add(primitive["indices"])
    for clip in doc.get("animations", []):
        used = sorted({c["sampler"] for c in clip["channels"]})
        remap = {old:new for new, old in enumerate(used)}
        clip["samplers"] = [clip["samplers"][i] for i in used]
        for channel in clip["channels"]:
            channel["sampler"] = remap[channel["sampler"]]
        for sampler in clip["samplers"]:
            accessors.update((sampler["input"], sampler["output"]))
    used = sorted(accessors)
    remap = {old:new for new, old in enumerate(used)}
    for mesh in doc["meshes"]:
        for primitive in mesh["primitives"]:
            primitive["attributes"] = {k:remap[v] for k,v in primitive["attributes"].items()}
            if "indices" in primitive:
                primitive["indices"] = remap[primitive["indices"]]
    for clip in doc.get("animations", []):
        for sampler in clip["samplers"]:
            for field in ("input", "output"):
                sampler[field] = remap[sampler[field]]
    doc["accessors"] = [doc["accessors"][i] for i in used]
    owners = doc["accessors"]+doc.get("images", [])
    if any("uri" in image for image in doc.get("images", [])):
        raise ValueError("External images are unsupported")
    views = sorted({o["bufferView"] for o in owners if "bufferView" in o})
    view_map, new_views, packed = {}, [], bytearray()
    for index in views:
        view = doc["bufferViews"][index]
        start, length = view.get("byteOffset", 0), view["byteLength"]
        if view["buffer"] != 0 or start < 0 or length < 0 or start+length > len(binary):
            raise ValueError("Invalid buffer view")
        packed.extend(bytes(-len(packed) % 4))
        view_map[index] = len(new_views)
        new_views.append(dict(view, byteOffset=len(packed)))
        packed.extend(binary[start:start+length])
    for owner in owners:
        if "bufferView" in owner:
            owner["bufferView"] = view_map[owner["bufferView"]]
    doc["bufferViews"] = new_views
    doc["buffers"][0]["byteLength"] = len(packed)
    return encode(doc, bytes(packed))


def geometry_signature(blob):
    doc, data = parse(blob)

    def view_hash(index):
        view = doc["bufferViews"][index]
        start = view.get("byteOffset", 0)
        return hashlib.sha256(data[start:start+view["byteLength"]]).hexdigest()

    def accessor(index):
        item = dict(doc["accessors"][index])
        item["bufferView"] = view_hash(item["bufferView"])
        return item

    return dict(meshes=[[(p.get("mode", 4), p.get("material"),
                          {k:accessor(v) for k,v in p["attributes"].items()},
                          accessor(p["indices"]) if "indices" in p else None)
                         for p in mesh["primitives"]] for mesh in doc["meshes"]],
                images=[view_hash(i["bufferView"]) for i in doc.get("images", [])],
                nodes=doc["nodes"], materials=doc.get("materials", []))


def shared_uniform_tracks(blob, times, reference):
    selected = {n:(times, keys.positions(t, times)) for n,t in reference.items()}
    encoded = keys.encode_tracks(blob, selected)
    doc, data = parse(encoded)
    clip, = doc["animations"]
    shared = clip["samplers"][0]["input"]
    for sampler in clip["samplers"]:
        sampler["input"] = shared
    return encode(doc, data)


def audit():
    source, manifest = keys.bank.choose.export.candidate()
    bank_blob = keys.bank.build(source, 12)
    base = compact(bank_blob)
    signature = geometry_signature(bank_blob)
    if geometry_signature(base) != signature:
        raise ValueError("Compaction changed geometry")
    reference = keys.tracks(base)
    checks = keys.bank.local_checks(hashlib.sha256(bank_blob).hexdigest(), manifest["glb_sha256"])
    rows = []
    for count in (3, 4, 5):
        times = np.linspace(0, 1, count)
        candidate = compact(shared_uniform_tracks(base, times, reference))
        if geometry_signature(candidate) != signature:
            raise ValueError("Key compaction changed geometry")
        actual = keys.tracks(candidate)
        errors = {n:keys.deviation(reference[n], actual[n]) for n in reference}
        worst = max(e["max_error_mm"] for e in errors.values())
        lower = max(0., checks["minimum_swept_lower_bound_mm"]-worst)
        rows.append(dict(keys_per_track=count, bytes=len(candidate), bytes_saved=len(base)-len(candidate),
                         sha256=hashlib.sha256(candidate).hexdigest(), errors=errors,
                         static_surface_lower_bound_mm=lower,
                         passes=worst <= keys.ERROR_LIMIT_MM and lower > 0))
    return dict(schema="daedalus.web_compact_animation.v1", source_sha256=manifest["glb_sha256"],
                bank_sha256=hashlib.sha256(bank_blob).hexdigest(), bank_bytes=len(bank_blob),
                compact_baseline_sha256=hashlib.sha256(base).hexdigest(), compact_baseline_bytes=len(base),
                error_limit_mm=keys.ERROR_LIMIT_MM, rows=rows,
                scope="Restricted single-buffer GLB compaction preserves mesh accessor bytes and images. "
                      "Savings compare with an equally compact baseline. No WEB result is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
