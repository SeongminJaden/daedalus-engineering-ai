"""Compare fixed source camera rays across synthetic workcell precision controls."""
import hashlib
import io
import json

import numpy as np
import trimesh

from scripts.check_workcell_motion_silhouette import GRID, TIMES, VIEWS, hits, silhouette_rays
from scripts.prepare_complex_workcell_motion import TRACKS, build, sample
from scripts.screen_complex_bushing_quantization import quantize


def geometry(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    moving, fixed = {}, []
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        if name in TRACKS:
            moving[name] = np.asarray(mesh.triangles)
        else:
            fixed.append(np.asarray(mesh.triangles))
    if set(moving) != set(TRACKS):
        raise ValueError("Changed pin roster")
    fixed = np.concatenate(fixed)
    return moving, fixed, fixed.min(axis=1), fixed.max(axis=1)


def observe(scene, offsets, name, eye, rays):
    moving, fixed, low, high = scene
    target = hits(moving[name]+offsets[name], eye, rays)
    mask = np.isfinite(target)
    if not mask.any():
        return target, np.zeros(len(rays), dtype=bool)
    points = np.vstack([eye, eye+rays[mask]*target[mask, None]])
    lo, hi = points.min(axis=0), points.max(axis=0)
    subset = fixed[(high >= lo).all(axis=1) & (low <= hi).all(axis=1)]
    blocker = hits(subset, eye, rays)
    for other in TRACKS:
        if other != name:
            blocker = np.minimum(blocker, hits(moving[other]+offsets[other], eye, rays))
    return target, mask & (blocker >= target-1e-7)


def compare_observations(ref, candidate):
    a, av = ref
    b, bv = candidate
    ah, bh = np.isfinite(a), np.isfinite(b)
    both = av & bv
    return dict(source_hits=int(ah.sum()), candidate_hits=int(bh.sum()),
                source_visible=int(av.sum()), candidate_visible=int(bv.sum()),
                hit_changes=int((ah != bh).sum()), visibility_changes=int((av != bv).sum()),
                max_visible_depth_delta_mm=float(np.max(np.abs(a[both]-b[both]))*1000) if both.any() else None)


def audit():
    source, _ = build()
    candidates = {str(bits): quantize(source, bits)[0] for bits in (12, 14)}
    scenes = {"source": geometry(source), **{k: geometry(v) for k, v in candidates.items()}}
    offsets_by_time = {time: sample(source, time) for time in TIMES}
    for candidate in candidates.values():
        if any(sample(candidate, time) != offsets_by_time[time] for time in TIMES):
            raise ValueError("Synthetic precision control changed pin motion")
    rows = []
    for view, eye in VIEWS.items():
        eye = np.asarray(eye)
        for time in TIMES:
            offsets = offsets_by_time[time]
            for name in TRACKS:
                rays = silhouette_rays(scenes["source"][0][name]+offsets[name], eye, GRID)
                ref = observe(scenes["source"], offsets, name, eye, rays)
                for bits in candidates:
                    candidate = observe(scenes[bits], offsets, name, eye, rays)
                    rows.append(dict(bits=int(bits), view=view, time_s=time, node=name,
                                     **compare_observations(ref, candidate)))
    return dict(schema="daedalus.workcell_motion_camera_transfer.v1",
                source_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256={k: hashlib.sha256(v).hexdigest() for k, v in candidates.items()},
                grid=GRID, rows=rows, scope="Fixed source perspective rays and opaque triangles. "
                "Synthetic translation tracks are shared by construction. No rendered pixels, "
                "sensor noise, materials, service output or playback assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
