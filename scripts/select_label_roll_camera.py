"""Select a fixed camera for sampled rotating-spool cue visibility."""
import io
import json
import subprocess
import sys

import numpy as np
from scipy.spatial.transform import Rotation
import trimesh

from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_complex_workcell_motion import SOURCE
from scripts.prepare_label_roll_rotation import PIVOT, ANGLE_DEG, build, source_build, SPOOL, sha, SOURCE_SHA
from scripts.prepare_workcell_label_roll import CENTER
from scripts.prepare_workcell_label_roll_motion import TIMES, TRACKS
from scripts.project_complex_workcell_motion import project
from scripts.review_workcell_label_roll import mesh_at
from scripts.screen_label_roll_rotation_cues import anchor, ANCHORS

EYES = {
    "reference": [1.85, 1.05, -.20],
    "lower": [1.85, .90, -.20],
    "left": [1.85, 1.00, -.45],
    "right": [1.85, 1.00, .05],
    "lower_left": [1.85, .80, -.40],
}


def select(candidates):
    """Maximize worst-time visibility, then total visibility and spacing."""
    eligible = [r for r in candidates if r["unresolved"] == 0 and r["min_visible"] >= 1]
    if not eligible:
        return None
    return max(eligible, key=lambda r: (r["min_visible"], r["total_visible"],
                                       r["min_spacing_px"], -r["order"]))["name"]


def report():
    source = source_build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed source")
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    spool = scene.geometry[SPOOL]
    names = sorted(n for n in scene.graph.nodes_geometry if n.startswith("label-roll-"))
    if len(names) != 6:
        raise ValueError("Changed fixture")
    meshes = {n: mesh_at(scene, n) for n in names}
    base_max = float(trimesh.load_scene(SOURCE, process=False).bounds[1, 0])
    points = {name: anchor(spool.vertices, spool.faces, spool.visual.uv, uv)[0]
              for name, uv in ANCHORS.items()}
    frames = []
    for tick in (0, 4, 8):
        rot = Rotation.from_rotvec([0, np.deg2rad(ANGLE_DEG * TIMES[tick] / TIMES[-1]), 0])
        tris = []
        for n in names:
            tri = meshes[n].triangles
            if n == SPOOL:
                tri = rot.apply((tri - PIVOT).reshape(-1, 3)).reshape(tri.shape) + PIVOT
            tris.append(tri + np.asarray(TRACKS[n][tick] if n in TRACKS else [0, 0, 0]))
        positions = [rot.apply(p - PIVOT) + PIVOT + np.asarray(TRACKS[SPOOL][tick])
                     for p in points.values()]
        frames.append((TIMES[tick], np.concatenate(tris), positions))
    candidates = []
    for order, (name, eye) in enumerate(EYES.items()):
        eye = np.asarray(eye)
        rows, counts, spacings, unresolved = [], [], [], 0
        for time, triangles, positions in frames:
            pixels, _ = project(positions, eye, CENTER + [0, .865, 0], [0, 0, -1])
            visible = []
            for label, p, pixel in zip(points, positions, pixels, strict=True):
                if min(p[0], eye[0]) <= base_max:
                    raise ValueError("Base may occlude ray")
                delta = p - eye
                distance = float(np.linalg.norm(delta))
                hit, _ = first_hit(triangles, eye, delta / distance, with_index=True)
                if not np.isfinite(hit) or hit > distance + 1e-6:
                    status = "unresolved"
                    unresolved += 1
                elif hit < distance - 1e-6:
                    status = "occluded"
                elif not (0 <= pixel[0] < 1280 and 0 <= pixel[1] < 720):
                    status = "out_of_frame"
                else:
                    status = "visible"
                    visible.append(pixel)
                rows.append(dict(time_s=time, anchor=label, status=status, pixel_xy=pixel.tolist()))
            counts.append(len(visible))
            if len(visible) > 1:
                spacings.extend(float(np.linalg.norm(a - b)) for i, a in enumerate(visible)
                                for b in visible[i + 1:])
            else:
                spacings.append(0.0)
        candidates.append(dict(name=name, order=order, eye_m=eye.tolist(), min_visible=min(counts),
                               total_visible=sum(counts), min_spacing_px=min(spacings),
                               unresolved=unresolved, rows=rows))
    return dict(schema="daedalus.label_roll_camera_selection.v1", source_sha256=SOURCE_SHA,
                candidate_sha256=sha(build()), selected=select(candidates), candidates=candidates,
                scope="Fixed pinhole views, four UV anchors at 0, 1 and 2 s. "
                      "Double-sided first-hit rays only. No rendering, detector or service evaluation.")


if __name__ == "__main__":
    if "--worker" in sys.argv:
        result = report()
    else:
        proc = subprocess.run([sys.executable, "-m", __spec__.name, "--worker"],
                              capture_output=True, text=True, check=True, timeout=120)
        result = json.loads(proc.stdout)
    print(json.dumps(result, indent=2, allow_nan=False))
