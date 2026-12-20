"""Measure pitch and horizontal sample-phase sensitivity in a fixed physical field."""
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_seam_camera import camera_fixture, changed, decode, depth, place

PITCHES_UM = (.25, 1, 2, 4, 8)
PHASES = (-.375, -.125, .125, .375)
FIELD_UM = (32, 16)


def cropped_faces(vertices, faces, center):
    # Bound the crop once including the largest binary32 translation error.
    x = vertices[faces, 0]
    return faces[(x.min(axis=1) < center[0]+.002) & (x.max(axis=1) > center[0]-.002)]


def study():
    base, pair, faces, center = camera_fixture()
    local = [m.vertices for _, m, _ in pair]
    origins = {}
    for origin in (64, 4096):
        blobs = [place(raw, origin) for raw, _, _ in pair]
        decoded = [decode(blob, raw, origin) for blob, (raw, _, _) in zip(blobs, pair)]
        if not all(np.array_equal(a, b) for a, b in zip(local, decoded)):
            raise ValueError("Unexpected local vertex change")
        origins[origin] = [sha256(b).hexdigest() for b in blobs]
    subset = cropped_faces(local[0], faces, center)
    rows = []
    for pitch in PITCHES_UM:
        size = tuple(int(length / pitch) for length in FIELD_UM)
        for phase in PHASES:
            camera = center + np.array([phase*pitch*1e-6, 0., 0.])

            def mask(origin, mode):
                return changed(*(depth(v, subset, camera, origin, mode, pitch=pitch*1e-6, size=size)
                                 for v in local))

            truth = mask(0, "reference")
            checks = []
            for origin in origins:
                for mode in ("world32", "relative32", "subtract64"):
                    observed = mask(origin, mode)
                    checks.append(dict(origin_m=origin, mode=mode, missed=int((truth & ~observed).sum()),
                                       spurious=int((~truth & observed).sum())))
            rows.append(dict(pitch_um=pitch, phase_pixels=phase, resolution=list(size),
                             reference_changes=int(truth.sum()), checks=checks))
    return dict(schema="daedalus.seam_sampling.v1", source_sha256=base["source_sha256"],
                pair_sha256={str(k):v for k,v in origins.items()}, field_um=list(FIELD_UM), results=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
