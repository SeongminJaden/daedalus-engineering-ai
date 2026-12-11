"""Render detached job 400 rails from below using material sidedness and geometric controls."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_rail_section_height import DATA
from scripts.measure_roller_visibility import depth_map


def rail_images(parts, z, target_x=.575, shape=(1220, 20)):
    target = [target_x, .740, z]
    args = (target, 1, -1, .001, shape)
    two_sided = -depth_map(parts, *args)[0]
    facing = [(name, mesh.submesh([mesh.face_normals[:, 1] < 0], append=True, repair=False))
              for name, mesh in parts if (mesh.face_normals[:, 1] < 0).any()]
    front = -depth_map(facing, *args)[0]
    return front, two_sided


def compare(directory):
    hashes = json.loads((DATA / "workcell-web-400-rail-bench-contact.json").read_text())["sha256"]
    reference = {}
    rows = []
    for asset, filename in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        path = directory / filename
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != hashes[asset]:
            raise ValueError("Unexpected job 400 geometry")
        length, kind = struct.unpack_from("<II", raw, 12)
        if kind != 0x4E4F534A:
            raise ValueError("Missing GLB JSON header")
        gltf = json.loads(raw[20:20 + length])
        meshes = trimesh.load_scene(path, process=False).dump()
        for side, z in enumerate((.015, -.415)):
            name = f"rail-{side}"
            node, = [n for n in gltf["nodes"] if n.get("name") == name]
            primitives = gltf["meshes"][node["mesh"]]["primitives"]
            flags = [gltf["materials"][p["material"]].get("doubleSided", False) if "material" in p else False
                     for p in primitives]
            if len(set(flags)) != 1:
                raise ValueError("This comparison expects uniform sidedness on each rail")
            rail, = [m for m in meshes if m.metadata["name"] == name]
            front, both = rail_images([(name, rail)], z)
            observed = both if flags[0] else front
            if asset == "source":
                if not np.isfinite(observed).all():
                    raise ValueError("Incomplete reference image")
                reference[name] = observed
            visible = np.isfinite(observed)
            delta_mm = (observed[visible] - reference[name][visible]) * 1000
            far = delta_mm > 30
            rows.append(dict(asset=asset, rail=name, primitive_double_sided=flags, pixels=observed.size,
                             front_hits=int(np.isfinite(front).sum()), two_sided_hits=int(np.isfinite(both).sum()),
                             material_hits=int(visible.sum()), beyond_30mm=int(far.sum()),
                             far_height_shift_mm=[float(delta_mm[far].min()), float(delta_mm[far].max())] if far.any() else None))
    return dict(job=400, sha256=hashes, pitch_mm=1., shape_rows_cols=[20,1220], rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    print(json.dumps(compare(parser.parse_args().workcell), indent=2, allow_nan=False))
