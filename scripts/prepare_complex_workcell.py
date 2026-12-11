"""Build a Y-up glTF workcell and measure its exported task references.

Generate the input plate with scripts/prepare_fiducial_target.py first.
Run python -m scripts.prepare_complex_workcell TAG.glb OUTPUT_DIR.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

if __package__:
    from .prepare_app_workcell import box, fixture, rod
else:
    from prepare_app_workcell import box, fixture, rod


# RGB pixels of the 160 px AprilTag 36h11 ID 17 from prepare_fiducial_target.py.
TAG_RGB_SHA256 = "8d8f3e8d77ea427cd9f81bf3f10390d6b0f2b696f850acfea85fd16df0976a6c"


def cable():
    """Sweep a 6 mm round jacket along a two-span sagging route."""
    x = np.linspace(0, 1.15, 129)
    phase = 4 * np.pi * x / 1.15
    z = .758 + .009 * np.cos(phase)
    slope = -.009 * 4 * np.pi / 1.15 * np.sin(phase)
    normal = np.column_stack((-slope, np.zeros_like(x), np.ones_like(x)))
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    angles = np.arange(24) * np.pi / 12
    path = np.column_stack((x, np.zeros_like(x), z))
    rings = path[:, None, :] + .003 * (np.cos(angles)[:, None] * [0, 1, 0]
                                      + np.sin(angles)[:, None] * normal[:, None, :])
    a = np.arange((len(x) - 1) * 24)
    b = np.where(a % 24 == 23, a - 23, a + 1)
    sides = np.vstack((np.column_stack((a, b, b + 24)), np.column_stack((a, b + 24, a + 24))))
    edge = np.arange(1, 23)
    cap = np.column_stack((np.zeros_like(edge), edge, edge + 1))
    faces = np.vstack((sides, cap[:, ::-1], cap + len(a)))
    return trimesh.Trimesh(rings.reshape(-1, 3), faces, process=False)


def workcell(tag):
    scene = trimesh.Scene()
    # Construct on an XY bench, then map the vertical axis to glTF +Y.
    y_up = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]])
    steel = [167, 180, 192, 255]
    frame = [62, 79, 93, 255]

    def add(name, mesh, color=frame):
        if color is not None:
            mesh.visual.vertex_colors = color
        mesh.apply_transform(y_up)
        scene.add_geometry(mesh, node_name=name, geom_name=name)

    add("bench", box([1.32, .96, .035], [.58, .36, .7225]))
    for i, x in enumerate((-.03, 1.19)):
        for j, y in enumerate((-.07, .79)):
            add(f"leg-{i}-{j}", box([.06, .06, .705], [x, y, .3525]))
    for i, y in enumerate((-.015, .415)):
        add(f"rail-{i}", box([1.22, .02, .06], [.575, y, .77]))
    rollers, _ = fixture("conveyor", 24)
    for i, part in enumerate(rollers):
        add(f"roller-{i:02}", part.apply_translation([0, 0, .78]), steel)
        x = i * .05
        for j, y in enumerate((-.005, .4)):
            add(f"pin-{i:02}-{j}", rod([x, y, .78], [x, y + .005, .78], .006))

    # Closed lathe profile in mm, including the flange, chamfers and through bore.
    profile = [(11, 0), (26, 0), (27, 1), (27, 6), (26, 7), (20, 7),
               (19, 8), (19, 40), (18, 41), (11, 41), (10, 40), (10, 1), (11, 0)]
    bushing = trimesh.creation.revolve(np.array(profile) / 1000, sections=128)
    for i, x in enumerate((.06, .33, .60, .87)):
        blue = [32, 99, 151, 255]
        add(f"bin-{i}", box([.24, .24, .006], [x, .62, .743]), blue)
        for j, offset in enumerate((-.117, .117)):
            add(f"rim-x-{i}-{j}", box([.006, .24, .08], [x + offset, .62, .786]), blue)
            add(f"rim-z-{i}-{j}", box([.228, .006, .08], [x, .62 + offset, .786]), blue)
        for j in range(9):
            center = [x + (j % 3 - 1) * .07, .62 + (j // 3 - 1) * .07, .746]
            add(f"bushing-{i}-{j}", bushing.copy().apply_translation(center), steel)

    strand = cable()
    for i in range(8):
        add(f"cable-{i}", strand.copy().apply_translation([0, -.103 + .009 * i, 0]),
            [226, 110, 32, 255] if i % 2 else [45, 166, 160, 255])
    for i, x in enumerate((-.015, 1.165)):
        add(f"terminal-{i}", box([.03, .08, .035], [x, -.0715, .7575]))
    add("plate", box([.11, .11, .01], [1.10, .62, .745]), steel)
    add("tag17", tag.copy().apply_translation([1.05, .57, .7501]), None)
    return scene


def build(tag_path, output):
    tag_bytes = tag_path.read_bytes()
    tag = trimesh.load(io.BytesIO(tag_bytes), file_type="glb", force="mesh", process=False)
    if not np.allclose(tag.bounds, [[0, 0, 0], [.1, .1, 0]]):
        raise ValueError("Expected the 100 mm XY plate from prepare_fiducial_target.py")
    image = getattr(getattr(tag.visual, "material", None), "baseColorTexture", None)
    if (image is None or image.size != (160, 160)
            or hashlib.sha256(image.convert("RGB").tobytes()).hexdigest() != TAG_RGB_SHA256
            or not np.allclose(tag.visual.uv, tag.vertices[:, :2] * 10)
            or not np.allclose(tag.face_normals, [0, 0, 1])):
        raise ValueError("Expected the upright 36h11 ID 17 texture and UV coordinates")
    scene = workcell(tag)
    blob = scene.export(file_type="glb")
    saved = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    parts = saved.geometry
    if set(parts) != set(scene.geometry) or not np.allclose(saved.bounds, scene.bounds):
        raise ValueError("Scene layout changed on export")
    if not np.array_equal(parts["tag17"].visual.material.baseColorTexture,
                          tag.visual.material.baseColorTexture):
        raise ValueError("Marker texture changed on export")
    anchors = {}
    for family in ("roller", "bin", "bushing", "cable", "tag17"):
        rows = [m.bounds for name, m in sorted(parts.items()) if name.split("-")[0] == family]
        bounds = np.asarray(rows)
        anchors[family] = dict(count=len(rows), bounds_centers_m=bounds.mean(axis=1).tolist())
        if family in ("roller", "cable", "bin"):
            axis = 2 if family == "cable" else 0
            ordered = bounds[np.argsort(bounds[:, 0, axis])]
            gaps = ordered[1:, 0, axis] - ordered[:-1, 1, axis]
            anchors[family]["minimum_gap_m"] = float(gaps.min())
    manifest = dict(file="workcell.glb", sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                    source_plate_sha256=hashlib.sha256(tag_bytes).hexdigest(), units="metres",
                    up="+Y", bounds_m=saved.bounds.tolist(), nodes=len(saved.graph.nodes_geometry),
                    triangles=sum(len(m.faces) for m in parts.values()), anchors=anchors)
    output.mkdir(parents=True, exist_ok=True)
    (output / manifest["file"]).write_bytes(blob)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    record = build(args.tag, args.output)
    print(record["sha256"], record["triangles"], "triangles")
