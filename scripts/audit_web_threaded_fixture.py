"""Measure sampled radial thread clearances on the exported synthetic workcell."""
import io
import json

import numpy as np
import trimesh

from scripts.prepare_complex_workcell_motion import SHA
from scripts.prepare_web_threaded_fixture import ANGULAR, LENGTH, STATIONS, build, digest


def radial_hits(mesh, y, center, angles):
    segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, y, 0])
    if segments is None or not len(segments):
        raise ValueError("Missing thread section")
    p = segments[:, 0, :][:, [0, 2]] - center
    d = segments[:, 1, :][:, [0, 2]] - center - p
    cross = lambda a,b: a[..., 0]*b[..., 1]-a[..., 1]*b[..., 0]
    result = []
    for angle in angles:
        u = np.array([np.cos(angle), np.sin(angle)])
        den = cross(d, u)
        valid = np.abs(den) > 1e-14
        t = np.zeros(len(p))
        t[valid] = -cross(p[valid], u)/den[valid]
        radii = (p+t[:, None]*d) @ u
        hits = radii[valid & (t >= -1e-10) & (t <= 1+1e-10) & (radii > 0)]
        if not len(hits):
            raise ValueError("Unresolved radial section")
        result.append(hits)
    return result


def measure(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    def world(name):
        transform, geom = scene.graph[name]
        return scene.geometry[geom].copy().apply_transform(transform)
    rows = []
    angles = (np.arange(64)+.37)*2*np.pi/64
    for i, (x,z) in enumerate(STATIONS):
        screw, nut = world(f"thread-screw-{i}"), world(f"thread-nut-{i}")
        for fraction in (.2, .5, .8):
            y = .75 + LENGTH*fraction
            a, b = (radial_hits(m, y, np.array([x,z]), angles) for m in (screw,nut))
            gaps = np.array([min(n)-max(s) for s,n in zip(a,b,strict=True)])*1000
            rows.append(dict(station=i, axial_fraction=fraction, rays=len(gaps),
                             min_radial_gap_mm=float(gaps.min()), max_radial_gap_mm=float(gaps.max()),
                             negative_samples=int((gaps < 0).sum())))
    return rows


def audit():
    from scripts.beta_input_index import archived_scene_matches, web_sources

    nominal, control = build(), build(True)
    sources = web_sources()
    def history(blob):
        return dict(indexed_jobs=len(sources),
                    exact_matches=sorted(job for job, value in sources.items() if value == digest(blob)),
                    archived_scenes=archived_scene_matches(blob, sources))
    return dict(schema="daedalus.web_threaded_fixture.v1", base_sha256=SHA,
                nominal=dict(sha256=digest(nominal), bytes=len(nominal), sections=measure(nominal),
                             history=history(nominal)),
                phase_control=dict(sha256=digest(control), bytes=len(control), sections=measure(control),
                                   history=history(control)),
                thread_angular_segments=ANGULAR, phase_control_degrees=45,
                scope="Synthetic radial section samples of four fastener pairs. The control rotates "
                      "one screw thread by 45 degrees without axial advance. No continuous collision, "
                      "manufacturing qualification or service output is established.",
                live_job_list_verified=False, submission_authorized=False)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
