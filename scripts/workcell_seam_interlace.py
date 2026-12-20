"""Compare four subpixel exposures at equal ray count for a known edge direction."""
import json

import numpy as np

from scripts.workcell_seam_camera import camera_fixture, changed, depth
from scripts.workcell_seam_sampling import FIELD_UM, cropped_faces

PHASES = (-.375, -.125, .125, .375)
LAYOUTS = {
    "square": [(x, z) for x in (-.25, .25) for z in (-.25, .25)],
    "horizontal": [(x, 0.) for x in PHASES],
    "vertical": [(0., z) for z in PHASES],
}
SIZE = (4, 2)
PITCH = 8e-6


def sample(local, faces, center, offsets, mode):
    frames = []
    for x, z in offsets:
        camera = center + PITCH * np.array([x, 0., z])
        frames.append(changed(*(depth(v, faces, camera, 4096, mode, pitch=PITCH, size=SIZE) for v in local)))
    return np.stack(frames)


def study():
    base, pair, faces, center = camera_fixture()
    local = [m.vertices for _, m, _ in pair]
    subset = cropped_faces(local[0], faces, center)
    rows = []
    for shift in np.arange(-3.5, 4., 1.):
        target = center + np.array([shift*1e-6, 0., 0.])
        for layout, offsets in LAYOUTS.items():
            reference = sample(local, subset, target, offsets, "reference")
            checks = {}
            for mode in ("world32", "subtract64"):
                actual = sample(local, subset, target, offsets, mode)
                checks[mode] = dict(missed=int((reference & ~actual).sum()),
                                    spurious=int((~reference & actual).sum()))
            rows.append(dict(center_shift_um=float(shift), layout=layout,
                             reference_hits=int(reference.sum()), rays_per_image=int(reference.size),
                             checks=checks))
    return dict(schema="daedalus.seam_interlace.v1", source_sha256=base["source_sha256"],
                origin_m=4096, field_um=list(FIELD_UM), frame_pitch_um=PITCH*1e6,
                frame_size=list(SIZE), offsets_pixels=LAYOUTS, results=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
