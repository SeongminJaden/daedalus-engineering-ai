"""Check whether four named jackets reproduce the full workcell separator decisions."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import trimesh

from scripts.workcell_jacket_angle import DATA, ROOT
from scripts.workcell_jacket_redesign import study as classify

REFERENCE = "b30724c9dca4d4e59d5ba9cd83560a078031b9fe82545574290d1be61228dac2"
NAMES = ("cable-1","cable-2","cable-4","cable-5")


def triangles(scene,name):
    pose,geometry = scene.graph[name]
    return scene.geometry[geometry].copy().apply_transform(pose).triangles


def isolate(path,digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Changed workcell")
    original = trimesh.load_scene(io.BytesIO(raw),file_type="glb",process=False)
    small = trimesh.Scene()
    for name in NAMES:
        pose,geometry = original.graph[name]
        small.add_geometry(original.geometry[geometry].copy(),transform=pose,node_name=name,geom_name=name)
    blob = small.export(file_type="glb")
    restored = trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False)
    if set(restored.graph.nodes_geometry) != set(NAMES):
        raise ValueError("Wrong jacket set")
    counts = {}
    for name in NAMES:
        expected = triangles(original,name)
        if not np.array_equal(expected,triangles(restored,name)):
            raise ValueError("World triangles changed")
        counts[name] = len(expected)
    return blob,dict(parent_sha256=digest,parent_bytes=len(raw),subset_sha256=sha256(blob).hexdigest(),
                     subset_bytes=len(blob),triangles=counts)


def study(output=None, *, source_only=False):
    raw = (DATA/"workcell-jacket-redesign-v1.json").read_bytes()
    if sha256(raw).hexdigest() != REFERENCE:
        raise ValueError("Changed redesign archive")
    ref = json.loads(raw)
    source = DATA/"complex-workcell-001.glb"
    paths = [("source",source,ref["source_sha256"])]
    if not source_only:
        paths.append(("export",ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb",ref["comparison_sha256"]))
    result = dict(schema="daedalus.jacket_subset.v1",reference_sha256=REFERENCE,
                  scope="Local extraction after processing. Each subset is compared with the original source. "
                        "The export subset was never submitted as a separate job.")
    with TemporaryDirectory() as tmp:
        for key,path,digest in paths:
            blob,info = isolate(path,digest)
            candidate = Path(tmp)/f"{key}.glb"
            candidate.write_bytes(blob)
            report = classify(candidate)
            if report["rotation_controls"][1] != ref["rotation_controls"][int(key=="export")]:
                raise ValueError("Angular witnesses changed")
            if key=="export" and report["rows"] != ref["rows"]:
                raise ValueError("Width decisions changed")
            result[key] = dict(info,decisions=[(row["width_um"],row["status"]) for row in report["rows"]])
            if key=="source":
                source_blob = blob
    if output is not None:
        with output.open("xb") as stream:
            stream.write(source_blob)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-only",action="store_true")
    parser.add_argument("--fixture",type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.fixture,source_only=args.source_only),indent=2,allow_nan=False))
