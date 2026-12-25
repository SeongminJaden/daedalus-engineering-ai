"""Sample when moving workcell pins separate from fixed surfaces."""
import hashlib
import json

import numpy as np

from scripts.audit_web_pin_surface_proximity import fixed_surfaces, nearest
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_occlusion_workcell import digest

TIMES = (0., .125, .25, .375, .5, .625, .75, .875, 1.)


def audit(times=TIMES):
    times = tuple(times)
    if (not times or len(times)>9 or len(set(times))!=len(times)
            or any(not np.isfinite(t) or not 0 <= t <= 1 for t in times)):
        raise ValueError("Expected up to nine distinct times in [0,1]")
    source, _ = build()
    scene = geometry(source)
    triangles, owners = fixed_surfaces()
    cache = {}

    def measure(vertices):
        key = hashlib.sha256(vertices.tobytes()).hexdigest()
        if key not in cache:
            distances, indices = nearest(vertices, triangles)
            i = int(np.argmin(distances))
            cache[key] = dict(min_mm=float(distances[i]*1000),
                              nearest_node=str(owners[indices[i]]),
                              vertices_within_1mm=int(np.sum(distances <= .001)))
        return cache[key]

    initial = at_time(scene, 0.)
    held = {name: measure(initial[1][name][0]) for name in TRACKS}
    rows = []
    for t in sorted(times):
        state = at_time(scene, t)
        for name in TRACKS:
            rows.append(dict(time_s=t, node=name, source=measure(state[1][name][0]),
                             held_at_initial=held[name]))
    return dict(schema="daedalus.web_pin_proximity_timeline.v1", source_sha256=digest(source),
                times_s=sorted(times), rows=rows, distinct_vertex_sets=len(cache),
                scope="Unsigned vertex-to-fixed-triangle distances at discrete times. "
                      "The held-at-initial control removes motion locally. No continuous "
                      "collision, solid containment or service result is established.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
