"""Inspect the active node graph of the translation-only workcell control, without decoding geometry."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
CONTROL = ROOT / "workcell-parent-control-v1.glb"
DIGEST = "b9a709ff3ef3031861f0f62fcabca264dfb6cbd37ee24a3f8d0021fbd8a905d2"
ZERO = (0., 0., 0.)


def manifest(blob):
    if len(blob) < 20:
        raise ValueError("Truncated GLB")
    magic, version, total, size, kind = struct.unpack_from("<4sIII4s", blob)
    if (magic, version, total, kind) != (b"glTF", 2, len(blob), b"JSON") or size > total-20:
        raise ValueError("Expected GLB 2.0 with a JSON manifest")
    return json.loads(blob[20:20+size])


def translation(node):
    if "matrix" in node:
        m = node["matrix"]
        if (len(m) != 16 or m[:12] != [1,0,0,0,0,1,0,0,0,0,1,0] or m[15] != 1
                or any(k in node for k in ("translation", "rotation", "scale"))):
            raise ValueError("Only static translations supported")
        return m[12:15]
    if node.get("rotation", [0,0,0,1]) != [0,0,0,1] or node.get("scale", [1,1,1]) != [1,1,1]:
        raise ValueError("Only static translations supported")
    return node.get("translation", ZERO)


def active(doc):
    nodes = doc["nodes"]
    scene = doc.get("scene", 0)
    if not 0 <= scene < len(doc["scenes"]) or doc.get("animations"):
        raise ValueError("Expected a static default scene")
    stack = [(i, ZERO, None) for i in doc["scenes"][scene]["nodes"]]
    seen, meshes = set(), {}
    while stack:
        i, origin, parent = stack.pop()
        if i in seen or not 0 <= i < len(nodes):
            raise ValueError("Repeated or invalid active node")
        seen.add(i)
        node = nodes[i]
        t = translation(node)
        if len(t) != 3 or not all(math.isfinite(x) for x in t):
            raise ValueError("Invalid translation")
        world = tuple(x+y for x,y in zip(origin,t))
        if "mesh" in node:
            name = node.get("name")
            if not name or name in meshes or not 0 <= node["mesh"] < len(doc["meshes"]):
                raise ValueError("Expected unique named mesh nodes and valid references")
            if "skin" in node or "EXT_mesh_gpu_instancing" in node.get("extensions", {}):
                raise ValueError("Unsupported placement representation")
            meshes[name] = (world, parent, node["mesh"])
        stack.extend((j, world, node.get("name") or "") for j in node.get("children", []))
    return meshes


def inspect_document(doc):
    raw = CONTROL.read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Changed source control")
    expected, actual = active(manifest(raw)), active(doc)
    common = sorted(expected.keys() & actual.keys())
    errors = {k: math.dist(expected[k][0], actual[k][0])*1e6 for k in common}
    detached = [k for k in common if actual[k][1] != "cell-origin"]
    missing = sorted(expected.keys()-actual.keys())
    extra = sorted(actual.keys()-expected.keys())
    maximum = max(errors.values(), default=None)
    return dict(source_sha256=DIGEST, active_mesh_nodes=len(actual), missing_names=missing,
                unexpected_names=extra, detached_names=detached, max_world_origin_error_um=maximum,
                mesh_references=len({row[2] for row in actual.values()}),
                flattened_with_origins_preserved=(not missing and not extra and all(row[1] is None for row in actual.values())
                                                  and maximum <= .001))


def check(path):
    blob = path.read_bytes()
    return dict(candidate_sha256=sha256(blob).hexdigest(), **inspect_document(manifest(blob)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    print(json.dumps(check(parser.parse_args().candidate), indent=2, allow_nan=False))
