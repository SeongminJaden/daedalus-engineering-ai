"""Occlusion check for source-locked tag pixels on the pinned animated workcell."""
import io
import json

import numpy as np
import trimesh

from scripts import tag_turn_payload as payload
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_complex_workcell_motion import TRACKS, build, sample


def blocked(eye, targets, triangles):
    # A triangle outside the closed box enclosing every ray segment cannot occlude one.
    pts = np.vstack((eye, targets))
    keep = np.all((triangles.max(axis=1) >= pts.min(axis=0)-1e-9) &
                  (triangles.min(axis=1) <= pts.max(axis=0)+1e-9), axis=1)
    candidates = triangles[keep]
    if not len(candidates):
        return np.zeros(len(targets), dtype=bool)
    result = []
    for delta in targets-eye:
        length = np.linalg.norm(delta)
        hit = first_hit(candidates, eye, delta/length)
        result.append(bool(hit <= length+1e-9))
    return np.array(result)


def probe_targets(blob, camera, uv=None):
    origin, basis = payload.projection(blob, camera)
    if uv is None:
        uv = (np.indices((6, 6))[::-1].reshape(2, -1)+2.5)/10
    pixels = np.floor(origin[:, :, None]+basis@uv)+.5
    actual = np.linalg.solve(basis, pixels-origin[:, :, None])
    if not np.all((actual>0)&(actual<1)):
        raise ValueError("Probe outside source plate")
    a, b, c = [payload.audit.trajectory(blob, u) for u in ((0,1),(1,1),(0,0))]
    targets = a[:,None,:] + (np.stack((b-a,c-a),axis=2)@actual).transpose(0,2,1)
    return targets


def workcell_mask(blob, camera, targets):
    motion, _ = build()
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    objects = {}
    for name in scene.graph.nodes_geometry:
        if name == payload.tag.TAG:
            continue
        transform, geom = scene.graph[name]
        objects[name] = scene.geometry[geom].copy().apply_transform(transform).triangles
    if len(objects) != 146 or not set(TRACKS).issubset(objects):
        raise ValueError("Incomplete workcell")
    eye = np.asarray(camera["eye"])
    times = payload.audit.channel.TIMES
    offsets = [sample(motion, t) for t in times]
    flags = np.zeros((len(times), targets.shape[1]), dtype=bool)
    blockers = {}
    for name, tri in sorted(objects.items()):
        if name in TRACKS:
            mask = np.array([blocked(eye, p, tri+off[name]) for p,off in zip(targets,offsets)])
        else:
            mask = blocked(eye, targets.reshape(-1,3), tri).reshape(flags.shape)
        if mask.any():
            blockers[name] = int(mask.sum())
            flags |= mask
    return flags, blockers, sum(len(t) for t in objects.values())


def report():
    blob, camera, _ = payload.inputs()
    flags, blockers, count = workcell_mask(blob, camera, probe_targets(blob, camera))
    times = payload.audit.channel.TIMES
    return dict(schema="daedalus.tag_visibility.v1", source_sha256=payload.tag.sha(blob),
                times_s=times.tolist(), other_triangles=count,
                clear_of_36=(~flags).sum(axis=1).tolist(), blocked_by=blockers,
                scope="Synthetic 1280 x 720 source only. Double-sided opaque intersections at or before "
                      "the plate count as blocked. No rendering or service measurement.")


if __name__ == "__main__":
    print(json.dumps(report(),indent=2,allow_nan=False))
