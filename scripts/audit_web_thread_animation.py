"""Verify the generated thread clip and its sampled radial clearance."""
import io
import json

import numpy as np
import trimesh

from scripts.audit_web_threaded_fixture import radial_hits
from scripts.beta_input_index import archived_scene_matches, web_sources
from scripts.prepare_web_thread_animation import animated, sample
from scripts.prepare_web_threaded_fixture import LENGTH, PITCH, STATIONS, digest


def audit():
    blob, base = animated()
    original = trimesh.load_scene(io.BytesIO(base), file_type="glb", process=False)
    clip = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    def world(scene, name):
        transform, geom = scene.graph[name]
        return scene.geometry[geom].copy().apply_transform(transform)
    for name in original.graph.nodes_geometry:
        before, after = world(original, name), world(clip, name)
        if (not np.array_equal(before.faces, after.faces) or before.vertices.shape != after.vertices.shape
                or not np.allclose(before.vertices, after.vertices, atol=1e-7, rtol=0)):
            raise ValueError("Initial geometry changed: " + name)
    x,z = STATIONS[0]
    pivot = np.array([x,.75,z])
    screw, head, nut = (world(original, name) for name in ("thread-screw-0", "thread-head-0", "thread-nut-0"))
    angles = (np.arange(64)+.37)*2*np.pi/64
    planes = [.75+LENGTH*f for f in (.25,.5,.75)]
    refs = [radial_hits(nut,y,np.array([x,z]),angles) for y in planes]
    rows = []
    for time in np.arange(9)/8:
        translation, rotation = sample(blob, time)
        expected = pivot + [0,PITCH*time,0]
        expected_rotation = trimesh.transformations.rotation_matrix(2*np.pi*time,[0,1,0])[:3,:3]
        if (not np.allclose(translation, expected, atol=1e-7, rtol=0)
                or not np.allclose(rotation, expected_rotation, atol=1e-6, rtol=0)):
            raise ValueError("Clip does not reproduce coupled motion")
        transform = np.eye(4)
        transform[:3,:3], transform[:3,3] = rotation, translation-rotation@pivot
        moved = screw.copy().apply_transform(transform)
        moved_head = head.copy().apply_transform(transform)
        # The same rigid transform must preserve the head-to-screw displacement.
        if not np.allclose(moved_head.center_mass-moved.center_mass,
                           rotation@(head.center_mass-screw.center_mass), atol=1e-8, rtol=0):
            raise ValueError("Head and screw separated")
        for y, nuts in zip(planes,refs,strict=True):
            hits = radial_hits(moved,y,np.array([x,z]),angles)
            gaps = np.array([min(n)-max(s) for s,n in zip(hits,nuts,strict=True)])*1000
            rows.append(dict(time_s=float(time), section_y_m=y, rays=len(gaps),
                             min_gap_mm=float(gaps.min()), negative_samples=int((gaps<0).sum())))
    sources = web_sources()
    return dict(schema="daedalus.web_thread_animation.v1", sha256=digest(blob), bytes=len(blob),
                base_sha256=digest(base), indexed_jobs=len(sources),
                exact_matches=sorted(j for j,h in sources.items() if h==digest(blob)),
                archived_scenes=archived_scene_matches(blob,sources), rows=rows,
                live_job_list_verified=False, submission_authorized=False,
                scope="Synthetic rigid clip and sampled radial sections. No continuous collision, "
                      "thread strength, service playback or optimizer result is established.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
