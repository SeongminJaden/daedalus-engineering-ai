"""Compare sparse full-scene visibility across camera sampling densities."""
import json

import numpy as np

from scripts import study_workcell_moving_shutter as shutter
from scripts.audit_web_visibility_return import geometry, at_time, first_hit, nearby
from scripts.audit_workcell_pin_image_samples import VIEWS, camera_rays
from scripts.bound_shutter_occlusion import interval


def classify(hit, other, screen_span):
    if not np.isfinite(hit):
        return "target_miss"
    if other < hit - 1e-7:
        return "scene_blocked"
    if screen_span is not None:
        return "shutter_blocked"
    return "visible"


def audit():
    source, _, omission = shutter.prepare()
    scene = geometry(omission)
    rows = []
    for time in (.25, .375, .5):
        static, pins = at_time(scene, time)
        vertices, target = pins[shutter.screen.TARGET]
        others = [tri for name, (_, tri) in pins.items() if name != shutter.screen.TARGET]
        center = np.asarray(shutter.screen.CENTER) + [
            np.interp(time, shutter.TIMES, shutter.OFFSETS), 0., 0.]
        half = np.asarray(shutter.screen.EXTENTS) / 2
        for view in ("original", "elevated"):
            eye = np.asarray(VIEWS[view])
            blockers = nearby(np.concatenate([static, *others]), eye, vertices)
            for size in (5, 9):
                counts = dict(outside_frame=0, target_miss=0, scene_blocked=0,
                              shutter_blocked=0, visible=0)
                for _, ray, in_frame in camera_rays(vertices, eye, size=size):
                    if not in_frame:
                        counts["outside_frame"] += 1
                        continue
                    hit = first_hit(target, eye, ray)
                    if not np.isfinite(hit):
                        counts["target_miss"] += 1
                        continue
                    other = first_hit(blockers, eye, ray)
                    span = interval(eye, eye + ray * max(0., hit - 1e-7),
                                    center - half, center + half, np.zeros(3))
                    counts[classify(hit, other, span)] += 1
                rows.append(dict(time_s=time, view=view, grid=size, **counts))
    return dict(schema="daedalus.shutter_scene_visibility.v1",
                source_sha256=shutter.screen.digest(source),
                omission_sha256=shutter.screen.digest(omission), rows=rows,
                scope="Sparse opaque scene rays with stationary or translated source pins and an axis-aligned shutter box. "
                      "Counts are not rendered pixel coverage or detection performance.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
