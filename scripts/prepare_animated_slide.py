"""Generate an animated prismatic slide and a matched frozen GLB control."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np
import trimesh


def parse(blob):
    magic, version, total = struct.unpack_from("<4sII", blob)
    if (magic, version, total) != (b"glTF", 2, len(blob)):
        raise ValueError("Expected a complete glTF 2.0 binary")
    size, kind = struct.unpack_from("<I4s", blob, 12)
    if kind != b"JSON":
        raise ValueError("Missing GLB JSON chunk")
    end = 20 + size
    document = json.loads(blob[20:end])
    if end == total:
        return document, b""
    binary_size, binary_kind = struct.unpack_from("<I4s", blob, end)
    if binary_kind != b"BIN\0" or end + 8 + binary_size != total:
        raise ValueError("Unexpected GLB binary chunk")
    return document, blob[end + 8:]


def encode(document, data):
    description = json.dumps(document, separators=(",", ":")).encode()
    description += b" " * (-len(description) % 4)
    data += bytes(-len(data) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(description) + len(data),
                        len(description), b"JSON") + description
            + struct.pack("<I4s", len(data), b"BIN\0") + data)


def build():
    scene = trimesh.Scene()
    for name, dims, x, color in (("carriage", [.04, .03, .02], 0., [35, 110, 160, 255]),
                                  ("stop", [.02, .04, .03], .07, [205, 130, 36, 255])):
        mesh = trimesh.creation.box(extents=dims)
        mesh.apply_translation([x, 0., 0.])
        mesh.visual.vertex_colors = color
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    document, data = parse(scene.export(file_type="glb"))
    samplers = []
    for values, dtype in (([[0.], [1.]], "SCALAR"), ([[0., 0., 0.], [.05, 0., 0.]], "VEC3")):
        arr = np.array(values, dtype="<f4")
        view = len(document["bufferViews"])
        document["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=arr.nbytes))
        samplers.append(len(document["accessors"]))
        document["accessors"].append(dict(bufferView=view, componentType=5126, count=len(arr),
                                          type=dtype, min=arr.min(axis=0).tolist(),
                                          max=arr.max(axis=0).tolist()))
        data += arr.tobytes()
    document["buffers"][0]["byteLength"] = len(data)
    frozen = encode(document, data)
    node = next(i for i, n in enumerate(document["nodes"]) if n.get("name") == "carriage")
    document["animations"] = [dict(name="slide", samplers=[dict(input=samplers[0], output=samplers[1],
                                   interpolation="LINEAR")], channels=[dict(sampler=0,
                                   target=dict(node=node, path="translation"))])]
    return encode(document, data), frozen


def record(blob):
    doc, _ = parse(blob)
    return dict(sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                nodes=len(doc.get("nodes", [])), animation_clips=len(doc.get("animations", [])),
                channels=[dict(clip=clip.get("name"), target=c["target"])
                          for clip in doc.get("animations", []) for c in clip["channels"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path)
    group.add_argument("--inspect", type=Path)
    args = parser.parse_args()
    if args.inspect:
        print(json.dumps(record(args.inspect.read_bytes()), indent=2))
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        records = {}
        for name, blob in zip(("animated-slide", "frozen-control"), build()):
            (args.output / f"{name}.glb").write_bytes(blob)
            records[name] = record(blob)
        print(json.dumps(records, indent=2))
