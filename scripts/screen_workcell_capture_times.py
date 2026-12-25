"""Screen sparse source image visibility and pin movement at fixed capture times."""
import json

import numpy as np

from scripts.audit_workcell_pin_image_samples import audit
from scripts.prepare_complex_workcell_motion import TRACKS, build, sample

TIMES = tuple(.25 + i / 32 for i in range(9))


def screen():
    image = audit(TIMES)
    animated, _ = build()
    rows = []
    for row in image["rows"]:
        offset = sample(animated, row["time_s"])[row["node"]]
        displacement = float(np.linalg.norm(offset))
        rows.append(dict(**row, displacement_m=displacement,
                         passes=row["visible"] >= 15 and displacement >= .01))
    usable = {view: [t for t in TIMES if all(r["passes"] for r in rows
                                               if r["view"] == view and r["time_s"] == t)]
              for view in image["views"]}
    return dict(schema="daedalus.workcell_capture_screen.v1",
                animated_sha256=image["animated_sha256"], times_s=list(TIMES),
                criteria=dict(min_visible_grid_samples=15, grid_samples=25,
                              min_translation_m=.01, require_all_pins=True),
                usable_sample_times_s=usable, rows=rows,
                scope="Sparse source rays and translation magnitudes at discrete times only. "
                      "No continuous visibility, tracking, rendered coverage or WEB result.")


if __name__ == "__main__":
    print(json.dumps(screen(), indent=2, allow_nan=False))
