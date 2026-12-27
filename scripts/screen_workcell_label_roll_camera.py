"""Screen fixed source-only camera views of the label-roll bore lip."""
import io
import json
import math

import numpy as np
import trimesh

from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_workcell_label_roll import CENTER, SHA, SOURCE, build, sha
from scripts.project_complex_workcell_motion import project

SOURCE_SHA = "15ef6d9f7e9c88ac96dec326f9f0b11fc32672150310a066540bb7a820792553"
VIEWS = {"overhead": [1.55, 1.20, -.20], "oblique": [1.85, 1.05, -.20]}


def audit():
    blob = build()
    if sha(blob) != SOURCE_SHA or sha(SOURCE.read_bytes()) != SHA:
        raise ValueError("Changed source")
    base = trimesh.load_scene(SOURCE, process=False)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    names = sorted(n for n in scene.graph.nodes_geometry if n.startswith("label-roll-"))
    if len(names) != 6 or base.bounds[1, 0] >= min(p[0] for p in VIEWS.values()):
        raise ValueError("Source separation changed")
    meshes = []
    for name in names:
        transform, geometry = scene.graph[name]
        meshes.append(scene.geometry[geometry].copy().apply_transform(transform).triangles)
    ends = np.cumsum([len(m) for m in meshes])
    triangles = np.concatenate(meshes)
    angles = np.arange(16) * (2 * np.pi / 16)
    points = CENTER + np.column_stack((.0105 * np.cos(angles), np.full(16, .885), .0105 * np.sin(angles)))
    target = CENTER + [0, .865, 0]
    rows = {}
    for name, eye in VIEWS.items():
        if min(points[:, 0].min(), eye[0]) <= base.bounds[1, 0]:
            raise ValueError("Base scene could occlude a ray")
        pixels, _ = project(points, eye, target, [0, 0, -1])
        samples = []
        for point, pixel in zip(points, pixels, strict=True):
            delta = point - eye
            distance = np.linalg.norm(delta)
            hit, face = first_hit(triangles, eye, delta / distance, with_index=True)
            if not math.isfinite(hit) or hit > distance + 1e-6:
                raise ValueError("Ray missed the source lip")
            blocked = hit < distance - 1e-6
            blocker = names[int(np.searchsorted(ends, face, side="right"))] if blocked else None
            in_frame = bool(0 <= pixel[0] < 1280 and 0 <= pixel[1] < 720)
            samples.append(dict(pixel_xy=pixel.tolist(), in_frame=in_frame, blocked_by=blocker))
        rows[name] = dict(eye_m=eye, clear_samples=sum(r["in_frame"] and r["blocked_by"] is None for r in samples),
                          samples=samples)
    return dict(schema="daedalus.workcell_label_roll_camera.v1", source_sha256=SOURCE_SHA,
                base_sha256=SHA, target="16 points on the top bore lip, radius 10.5 mm",
                camera=dict(width=1280, height=720, vfov_deg=50, target_m=target.tolist()), views=rows,
                scope="Source-only double-sided triangle rays at sampled lip points. "
                      "No rendered detection, lighting, real camera or service output is assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
