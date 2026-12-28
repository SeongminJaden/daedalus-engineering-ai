"""Choose a clear overhead view from source visibility before scoring STEP."""
import json

import numpy as np

from scripts import tag_turn_guard as guard

payload, visibility = guard.payload, guard.visibility


def camera_at(base, dx):
    return dict(base, **{key: (np.asarray(base[key])+[dx, 0, 0]).tolist()
                         for key in ("eye", "target")})


def assess(blob, base, camera, pixels):
    targets = visibility.probe_targets(blob, camera)
    projected, _ = payload.tag.project(targets.reshape(-1, 3), **camera)
    inside = np.all((projected >= 0) & (projected < [camera["width"], camera["height"]]), axis=1)
    flags, blockers, count = visibility.workcell_mask(blob, camera, targets)
    obstacle = guard.guard(np.asarray(base["target"]), 70)
    masked = visibility.blocked(np.asarray(camera["eye"]), targets.reshape(-1,3), obstacle)
    clear = inside.reshape(flags.shape) & ~flags & ~masked.reshape(flags.shape)
    ref = payload.projection(blob, camera)
    clean = not payload.mismatches(ref, ref, pixels).any()
    return dict(visible=clear.sum(axis=1).tolist(), other_triangles=count,
                blocked_by_workcell=blockers, outside_frame=int((~inside).sum()),
                eligible=bool(clean and clear.all()))


def report():
    blob, base, pixels = payload.inputs()
    rows = []
    for dx in (0., .2, .3, .35, .4, .5):
        camera = camera_at(base, dx)
        rows.append(dict(offset_x_m=dx, **assess(blob, base, camera, pixels)))
    chosen = next((r["offset_x_m"] for r in rows if r["eligible"]), None)
    step = payload.audit.channel.control.build()[0]
    errors = None
    if chosen is not None:
        camera = camera_at(base, chosen)
        errors = payload.sample(payload.projection(blob, camera), payload.projection(step, camera), pixels)
    return dict(schema="daedalus.tag_guard_view.v1", source_sha256=payload.tag.sha(blob),
                candidate_sha256=payload.tag.sha(step), guard_width_mm=70,
                times_s=payload.audit.channel.TIMES.tolist(), views=rows,
                first_clear_offset_m=chosen, step_cell_errors=errors,
                scope="First listed source view with 324 clear correct probes. Matched STEP shares "
                      "the source plane and occluders. No physical calibration or service measurement.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
