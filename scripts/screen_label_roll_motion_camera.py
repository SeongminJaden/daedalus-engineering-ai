"""Screen sampled bore-lip visibility during the authored label-roll motion."""
import io
import json

import numpy as np
import trimesh

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_complex_workcell_motion import SOURCE
from scripts.prepare_workcell_label_roll import CENTER
from scripts.prepare_workcell_label_roll_motion import TRACKS, build, sha
from scripts.project_complex_workcell_motion import project
from scripts.review_workcell_label_roll import mesh_at
from scripts.screen_workcell_label_roll_camera import VIEWS

TIMES = (0., .5, 1., 1.5, 2.)
CAMERAS = {**VIEWS, "along_slot": [1.55, 1.05, .15]}


def offsets(blob, time):
    if not np.isfinite(time) or not 0 <= time <= 2:
        raise ValueError("Time outside source clip")
    result = {}
    for name, row in tracks(blob, TRACKS).items():
        if row is None:
            raise ValueError("Missing root correspondence")
        result[name] = np.array([np.interp(time, row[1], row[2][:, i]) for i in range(3)])
    return result


def view_samples(meshes, shifts, eye, base_max_x):
    angles = np.arange(16) * (2*np.pi/16)
    shift = shifts["label-roll-spool"]
    points = CENTER + np.column_stack((.0105*np.cos(angles), np.full(16,.885), .0105*np.sin(angles))) + shift
    if min(points[:,0].min(), eye[0]) <= base_max_x:
        raise ValueError("Base scene can intersect a camera ray")
    pixels, _ = project(points, eye, CENTER+[0,.865,0], [0,0,-1])
    names = sorted(meshes)
    triangles = np.concatenate([meshes[n].triangles + shifts.get(n, np.zeros(3)) for n in names])
    ends = np.cumsum([len(meshes[n].faces) for n in names])
    samples = []
    for point, pixel in zip(points, pixels, strict=True):
        delta = point-np.asarray(eye)
        distance = np.linalg.norm(delta)
        hit, face = first_hit(triangles, eye, delta/distance, with_index=True)
        in_frame = bool(0 <= pixel[0] < 1280 and 0 <= pixel[1] < 720)
        if face is None or hit > distance + 1e-6:
            samples.append(dict(status="unresolved", in_frame=in_frame, pixel_xy=pixel.tolist()))
            continue
        blocker = names[int(np.searchsorted(ends, face, side="right"))] if hit < distance-1e-6 else None
        samples.append(dict(status="sampled", in_frame=in_frame, pixel_xy=pixel.tolist(), blocker=blocker))
    return dict(clear_samples=sum(r["status"] == "sampled" and r["in_frame"] and r["blocker"] is None
                                  for r in samples), samples=samples)


def audit():
    motion, static = build()
    scene = trimesh.load_scene(io.BytesIO(static), file_type="glb", process=False)
    names = [n for n in scene.graph.nodes_geometry if n.startswith("label-roll-")]
    if len(names) != 6:
        raise ValueError("Changed fixture nodes")
    meshes = {n:mesh_at(scene,n) for n in names}
    base_max_x = float(trimesh.load_scene(SOURCE, process=False).bounds[1,0])
    frozen_offsets = offsets(static, 0)
    views = {}
    for name, eye in CAMERAS.items():
        frozen = view_samples(meshes, frozen_offsets, eye, base_max_x)
        rows = []
        for time in TIMES:
            sample = view_samples(meshes, offsets(motion,time), eye, base_max_x)
            rows.append(dict(time_s=time, **sample))
        views[name] = dict(eye_m=eye, frozen=frozen, motion=rows)
    return dict(schema="daedalus.label_roll_motion_camera.v1", motion_sha256=sha(motion),
                static_sha256=sha(static), times_s=TIMES, views=views,
                scope="Fixed pinhole views and 16 double-sided lip rays per time. "
                      "Source geometry only. No rendered detection, service output or physical camera measurement.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
