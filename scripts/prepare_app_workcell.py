"""Build synthetic, metre-scale AeroPyle APP candidates. No service requests."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image
import trimesh


def box(size, center):
    part = trimesh.creation.box(extents=size)
    part.apply_translation(center)
    return part


def rod(start, end, radius):
    return trimesh.creation.cylinder(radius=radius, sections=24, segment=[start, end])


def panel(count, ramp):
    width = 32 * count
    y, x = np.indices((width, width))
    if ramp:
        pixels = np.stack((x * 255 // (width - 1), y * 255 // (width - 1),
                           np.full_like(x, 128)), axis=-1)
    else:
        bright = ((x // 4 + y // 4) % 2) * 255
        pixels = np.repeat(bright[:, :, None], 3, axis=2)
    surface = trimesh.Trimesh(vertices=[[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]],
                              faces=[[0, 1, 2], [0, 2, 3]], process=False)
    surface.visual = trimesh.visual.texture.TextureVisuals(
        uv=[[0, 0], [1, 0], [1, 1], [0, 1]], image=Image.fromarray(pixels.astype('uint8')))
    return [surface], {"texture_width_px": width, "texture_height_px": width,
                       "pattern": "xy-ramp" if ramp else "4px-checker"}


def fixture(family, count):
    if family in ("inspection-grid", "color-target"):
        return panel(count, family == "color-target")
    if family == "conveyor":
        return [rod((i * .05, 0, 0), (i * .05, .4, 0), .02) for i in range(count)], {
            "roller_count": count, "minimum_roller_gap_m": .01}
    if family == "louver":
        return [box((.001, .4, .1), (i * .011, 0, 0)) for i in range(count)], {
            "blade_count": count, "blade_thickness_m": .001}
    if family == "bin-stack":
        return [box((.19, .19, .1), (i * .2, j * .2, .05))
                for i in range(count) for j in range(count)], {
                    "separate_bins": count ** 2, "aisle_gap_m": .01}
    if family == "cable-bundle":
        return [rod((0, i * .009, 0), (.6, i * .009, .15), .003)
                for i in range(count)], {"strand_count": count, "strand_diameter_m": .006}
    raise ValueError(family)


def write_entry(archive, name, data):
    info = zipfile.ZipInfo(name)
    info.create_system = 3
    info.external_attr = 0o644 << 16
    archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)


def build(output, counts):
    rows = []
    with zipfile.ZipFile(output, "w") as archive:
        for family in ("conveyor", "louver", "bin-stack", "cable-bundle",
                       "inspection-grid", "color-target"):
            for count in counts:
                parts, reference = fixture(family, count)
                scene = trimesh.Scene()
                for idx, part in enumerate(parts):
                    name = f"{family}-{idx:04d}"
                    scene.add_geometry(part, node_name=name, geom_name=name)
                blob = scene.export(file_type="glb")
                loaded = trimesh.load_scene(io.BytesIO(blob), file_type="glb")
                assert len(loaded.geometry) == len(parts)
                assert np.allclose(loaded.bounds, scene.bounds)
                triangles = sum(len(mesh.faces) for mesh in loaded.geometry.values())
                assert triangles == sum(len(part.faces) for part in parts)
                if "texture_width_px" in reference:
                    image = next(iter(loaded.geometry.values())).visual.material.baseColorTexture
                    assert np.array_equal(np.asarray(image), np.asarray(parts[0].visual.material.image))
                filename = f"{family}-{count}.glb"
                write_entry(archive, filename, blob)
                rows.append(dict(file=filename, family=family, reference=reference,
                                 triangles=triangles, nodes=len(parts), bytes=len(blob),
                                 sha256=hashlib.sha256(blob).hexdigest()))
        manifest = dict(units="metres", provenance="Procedural Daedalus primitives and pixel arrays",
                        stage="offline input", cases=rows)
        write_entry(archive, "manifest.json", json.dumps(manifest, indent=2) + "\n")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--counts", type=int, nargs="+", default=[4, 8, 16])
    args = parser.parse_args()
    if len(set(args.counts)) != len(args.counts) or not all(1 <= n <= 32 for n in args.counts):
        parser.error("counts must be distinct integers between 1 and 32")
    rows = build(args.output, args.counts)
    print(f"{len(rows)} verified GLBs, {sum(row['triangles'] for row in rows)} triangles")
