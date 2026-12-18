"""Measure how much of a two-class harness label survives a uniform base-color lookup."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import numpy as np
import trimesh

from scripts.prepare_app_workcell import rod

DOCS = Path(__file__).resolve().parents[1]/"docs/physical_ai"
NAMES = tuple(f"cable-{i}" for i in range(8))
PALETTE = ((45, 166, 160), (226, 110, 32))


def codes(blob):
    """Accept only the two uniform encodings used in these fixtures."""
    header = json.loads(blob[20:20+int.from_bytes(blob[12:16], "little")])
    scene = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
    result = {}
    for node in header["nodes"]:
        name = node.get("name")
        if name not in NAMES:
            continue
        if name in result:
            raise ValueError("Duplicate jacket")
        primitive, = header["meshes"][node["mesh"]]["primitives"]
        pose, key = scene.graph[name]
        mesh = scene.geometry[key]
        z = mesh.copy().apply_transform(pose).bounds[:, 2].mean()
        if abs(z-(.103-.009*NAMES.index(name))) > .0005:
            raise ValueError("Unexpected jacket position")
        if "COLOR_0" in primitive["attributes"] and "material" not in primitive:
            colors = mesh.visual.vertex_colors
            if not np.all(colors == colors[0]) or colors[0, 3] != 255:
                raise ValueError("Expected an opaque uniform vertex code")
            rgb = colors[0, :3]
            encoding = "vertex"
        else:
            material = header["materials"][primitive["material"]]["pbrMetallicRoughness"]
            if ("COLOR_0" in primitive["attributes"] or "baseColorTexture" not in material
                    or material.get("baseColorFactor", [1]*4) != [1]*4):
                raise ValueError("Expected an unmodified texture")
            image = mesh.visual.material.baseColorTexture
            if image.size != (1, 1):
                raise ValueError("Nonuniform texture requires spatial evaluation")
            rgb = np.asarray(image.convert("RGB"))[0, 0]
            encoding = "single_texel"
        result[name] = dict(rgb=rgb.tolist(), encoding=encoding)
    if set(result) != set(NAMES):
        raise ValueError("Incomplete bundle")
    return result


def score(reference, observed):
    """Best in-sample deterministic lookup, equal weight per strand."""
    groups = defaultdict(Counter)
    for name in NAMES:
        groups[tuple(observed[name]["rgb"])][tuple(reference[name]["rgb"])] += 1
    return dict(best_correct=sum(max(row.values()) for row in groups.values()),
                distinct_codes=len(groups), classes_per_code=[dict(rgb=list(rgb), counts=sorted(row.values()))
                                                              for rgb, row in sorted(groups.items())])


def control(ambiguous):
    scene = trimesh.Scene()
    for i, name in enumerate(NAMES):
        z = .103-.009*i
        jacket = rod([0, 0, z], [.2, 0, z], .003)
        code = int(i >= 4) if ambiguous else i % 2
        jacket.visual.vertex_colors = [*PALETTE[code], 255]
        scene.add_geometry(jacket, node_name=name, geom_name=name)
    return scene.export(file_type="glb")


def study(root, package=None):
    records = json.loads((DOCS/"workcell-web-400.json").read_text())["geometry"]
    cases = {}
    for key, filename in (("source","workcell.glb"),("export","workcell_glb.low.glb")):
        blob = (root/filename).read_bytes()
        digest = sha256(blob).hexdigest()
        if digest != records[key]["sha256"]:
            raise ValueError("Unexpected workcell digest")
        cases[key] = dict(sha256=digest, codes=codes(blob))
    # The local decoded derivative may have different pixel bytes. Score it separately.
    decoded = (root/"decoded.glb").read_bytes()
    previous = json.loads((DOCS/"workcell-web-400-diagonal.json").read_text())
    if sha256(decoded).hexdigest() != previous["sha256"]["decoded.glb"]:
        raise ValueError("Unexpected decoded workcell digest")
    cases["local_decode"] = dict(sha256=sha256(decoded).hexdigest(), codes=codes(decoded))
    fixtures = {"alternating":control(False), "grouped":control(True)}
    for name, blob in fixtures.items():
        cases[name] = dict(sha256=sha256(blob).hexdigest(), codes=codes(blob))
    if cases["source"]["codes"] != cases["alternating"]["codes"]:
        raise ValueError("Fixture labels do not match workcell")
    for row in cases.values():
        row["lookup"] = score(cases["source"]["codes"], row["codes"])
    if package:
        with ZipFile(package, "x") as archive:
            for name, blob in fixtures.items():
                archive.writestr(ZipInfo(name+".glb"), blob)
    return dict(schema="daedalus.jacket_codes.v1", strands=8, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--package", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.root, args.package), indent=2, sort_keys=True, allow_nan=False))
