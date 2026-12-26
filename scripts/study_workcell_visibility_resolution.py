"""Measure target ownership sensitivity to bounded camera-crop grid resolution."""
import json

import numpy as np

from scripts.audit_web_scene_raster import crop, projected, raster
from scripts.audit_web_target_raster import VIEWS_USED, pose_parts
from scripts.audit_workcell_pin_image_samples import VIEWS
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_threaded_fixture import digest

GRIDS = ((48, 32), (96, 64), (144, 96))


def audit():
    source, frozen = build()
    time = .5
    a = pose_parts(source, time)
    b = pose_parts(frozen, time)
    labels = {name: i for i, name in enumerate(sorted(a.keys() | b.keys()))}
    rows = []
    for view in VIEWS_USED:
        pa, pb = projected(a, VIEWS[view]), projected(b, VIEWS[view])
        for name in TRACKS:
            bounds = crop({name: pa[name]})
            for grid in GRIDS:
                _, la = raster(pa, bounds, labels, grid)
                # Shift the projected target by 1% of its crop width.
                shifted = dict(pa)
                vertices, faces = pa[name]
                vertices = vertices.copy()
                vertices[:, 0] += .01 * (bounds[1][0] - bounds[0][0])
                shifted[name] = (vertices, faces)
                am = la == labels[name]
                source_count = int(am.sum())
                for control, parts in (("frozen", pb), ("shifted_target", shifted)):
                    _, lb = raster(parts, bounds, labels, grid)
                    bm = lb == labels[name]
                    retained = int((am & bm).sum())
                    rows.append(dict(control=control, view=view, target=name, grid=list(grid),
                        source_cells=source_count, supplied_cells=int(bm.sum()),
                        retained_cells=retained, source_coverage=source_count/(grid[0]*grid[1]),
                        retained_fraction=retained/source_count if source_count else None))
    return dict(schema="daedalus.web_visibility_resolution.v1", source_sha256=digest(source),
                supplied_sha256=digest(frozen), time_s=time, rows=rows,
                scope="Synthetic frozen motion and a 1% projected target shift in fixed source crops. Cell-center ownership "
                      "is resolution dependent. The finest grid is a comparison, not ground truth. "
                      "No rendered detection, continuous visibility or WEB service is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
