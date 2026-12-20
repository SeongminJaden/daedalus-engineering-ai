"""Orthographic underside inspection of the local seam under two transform orders."""
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.measure_roller_visibility import depth_map
from scripts.workcell_seam_translation import TARGET, decode, fixture, merge, place, round_trip, variant

PITCH = .25e-6
SIZE = (128, 40)


def depth(vertices, faces, center, origin, mode, *, pitch=PITCH, size=SIZE):
    v = vertices.copy()
    if mode == "world32":
        v[:, 0] = (v[:, 0].astype(np.float32) + np.float32(origin)) - np.float32(origin + center[0])
    elif mode == "relative32":
        v[:, 0] = v[:, 0].astype(np.float32) + np.float32(origin - (origin + center[0]))
    elif mode == "subtract64":
        v[:, 0] = (v[:, 0] + (origin - (origin + center[0]))).astype(np.float32)
    elif mode == "reference":
        v[:, 0] -= center[0]
    else:
        raise ValueError("Unknown transform order")
    # Cull only triangles whose projected bounds cannot cover any ray in the crop.
    tri = v[faces][:, :, [0, 2]]
    radius = np.array(size) * pitch / 2
    target = np.array([0., center[2]])
    keep = np.all((tri.min(axis=1) <= target+radius) & (tri.max(axis=1) >= target-radius), axis=1)
    crop = trimesh.Trimesh(v, faces[keep], process=False)
    return depth_map([("fixture", crop)], np.array([0., 0., center[2]]),
                     1, -1, pitch=pitch, resolution=size)[0]


def changed(a, b):
    both = np.isfinite(a) & np.isfinite(b)
    mask = np.isfinite(a) != np.isfinite(b)
    mask[both] = np.abs(a[both]-b[both]) > 1e-6
    return mask


def camera_fixture():
    base, source, _ = fixture()
    scene = trimesh.load_scene(BytesIO(variant(source, TARGET, 500, True)), file_type="glb", process=False)
    mesh = merge(scene)
    pair = [round_trip(mesh, 0, gap) for gap in (0, 2)]
    faces = pair[0][1].faces
    center = pair[0][1].triangles[0, :2].mean(axis=0)
    return base, pair, faces, center


def study():
    base, pair, faces, center = camera_fixture()
    ref = [depth(m.vertices, faces, center, 0, "reference") for _, m, _ in pair]
    truth = changed(*ref)
    rows = []
    for origin in (64, 4096):
        blobs = [place(raw, origin) for raw, _, _ in pair]
        local = [decode(blob, raw, origin) for blob, (raw, _, _) in zip(blobs, pair)]
        for mode in ("world32", "relative32"):
            images = [depth(v, faces, center, origin, mode) for v in local]
            detected = changed(*images)
            rows.append(dict(origin_m=origin, mode=mode, pair_sha256=[sha256(b).hexdigest() for b in blobs],
                             missed=int((truth & ~detected).sum()), spurious=int((~truth & detected).sum()),
                             changed_pixels=int(detected.sum()),
                             depth_disagreements=[int(changed(a,b).sum()) for a,b in zip(ref,images)]))
    return dict(schema="daedalus.seam_camera.v1", source_sha256=base["source_sha256"],
                resolution=list(SIZE), pitch_um=PITCH*1e6, reference_changes=int(truth.sum()),
                center_xz_m=center[[0,2]].tolist(), results=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
