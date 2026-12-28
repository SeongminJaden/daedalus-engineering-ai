"""Check whether camera sampling alone obscures the held-key signature."""
import itertools
import json

import numpy as np

from scripts import tag_turn_payload as payload


def sweep(source, candidate, pixels, divisor):
    def shift(pose, x, y):
        origin, basis = pose
        return origin/divisor + [x, y], basis/divisor

    cases = []
    for x, y in itertools.product(np.arange(4)/4, repeat=2):
        reference = shift(source, x, y)
        baseline = payload.sample(reference, reference, pixels)
        observed = payload.sample(reference, shift(candidate, x, y), pixels)
        cases.append((baseline, observed))
    errors = np.array(cases)
    valid = errors[:, 0, :] == 0
    moving = errors[:, 1, 3::2][valid[:, 3::2]]
    keys = errors[:, 1, ::2][valid[:, ::2]]
    return dict(width=1280//divisor, height=720//divisor,
                clean_source_frames=int(valid.sum()), source_frames=int(valid.size),
                clean_moving_frames=int(moving.size),
                held_errors_range=[int(moving.min()), int(moving.max())] if moving.size else None,
                clean_key_frames=int(keys.size),
                clean_key_disagreements=int(np.count_nonzero(keys)) if keys.size else None)


def report():
    blob, camera, pixels = payload.inputs()
    step = payload.audit.channel.control.build()[0]
    if (camera["width"], camera["height"]) != (1280, 720):
        raise ValueError("Unexpected reference resolution")
    a, b = [payload.projection(c, camera) for c in (blob, step)]
    return dict(schema="daedalus.tag_pixel_phase.v1", source_sha256=payload.tag.sha(blob),
                candidate_sha256=payload.tag.sha(step), offsets_px=[0, .25, .5, .75],
                rows=[sweep(a,b,pixels,n) for n in (1,2,4,8,16)],
                scope="Matched image-plane offsets on both axes. Count STEP errors only where all "
                      "36 source probes agree. Synthetic nearest samples without detection or rendering.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
