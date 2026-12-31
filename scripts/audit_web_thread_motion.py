"""Screen sampled helical screw motion against a fixed synthetic nut."""
import io
import json

import numpy as np
import trimesh

from scripts.audit_web_threaded_fixture import radial_hits
from scripts.prepare_web_threaded_fixture import LENGTH, PITCH, STATIONS, build, digest


def motion_gaps(screw, nut):
    x, z = STATIONS[0]
    center = np.array([x, .75, z])
    angles = (np.arange(64)+.37)*2*np.pi/64
    planes = [.75+LENGTH*f for f in (.25, .5, .75)]
    reference = [radial_hits(nut, y, np.array([x,z]), angles) for y in planes]
    for turn in (0., .25, .5, .75, 1.):
        for mode in ("coupled", "rotation_only"):
            transform = trimesh.transformations.rotation_matrix(2*np.pi*turn, [0,1,0], point=center)
            advance = PITCH*turn if mode == "coupled" else 0.
            transform[1, 3] += advance
            moved = screw.copy().apply_transform(transform)
            for y, nuts in zip(planes, reference, strict=True):
                screws = radial_hits(moved, y, np.array([x,z]), angles)
                gaps = np.array([min(n)-max(s) for s,n in zip(screws,nuts,strict=True)])*1000
                yield turn, mode, advance, y, gaps


def audit():
    blob = build()
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    def world(name):
        transform, geom = scene.graph[name]
        return scene.geometry[geom].copy().apply_transform(transform)

    rows = []
    for turn, mode, advance, y, gaps in motion_gaps(world("thread-screw-0"), world("thread-nut-0")):
        rows.append(dict(turn=turn, mode=mode, advance_mm=advance*1000, section_y_m=y,
                         rays=len(gaps), min_radial_gap_mm=float(gaps.min()),
                         max_radial_gap_mm=float(gaps.max()), negative_samples=int((gaps<0).sum())))
    return dict(schema="daedalus.web_thread_motion.v1", source_sha256=digest(blob), rows=rows,
                scope="One synthetic fastener pair, five angular samples and three common interior planes. "
                      "Coupled motion advances one pitch per turn. Radial section samples do not certify "
                      "continuous collision, thread strength or service output.", submission_authorized=False)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
