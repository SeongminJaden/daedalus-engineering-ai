"""Compare a raised workcell pin's image-space ownership in a focused camera crop."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_web_scene_raster import crop, projected, raster, remove_node, scene_parts
from scripts.audit_workcell_pin_image_samples import VIEWS
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_threaded_fixture import digest

TARGET = "pin-00-0"
TIME = .5
VIEWS_USED = ("original", "elevated")


def pose_parts(blob, time):
    if not np.isfinite(time) or not 0 <= time <= 1:
        raise ValueError("Time outside clip")
    doc, _ = parse(blob)
    for clip in doc.get("animations", []):
        for channel in clip["channels"]:
            target = channel["target"]
            if target["path"] != "translation" or doc["nodes"][target["node"]].get("name") not in TRACKS:
                raise ValueError("Unsupported scene animation")
    motion = tracks(blob)
    if any(track is None for track in motion.values()):
        raise ValueError("Unresolved pin transforms")
    parts = scene_parts(blob)
    for name, (_, keys, xyz) in motion.items():
        if name not in parts:
            continue
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        initial = np.asarray(node.get("translation", [0, 0, 0]), dtype=float)
        position = np.array([np.interp(time, keys, xyz[:, i]) for i in range(3)])
        vertices, faces = parts[name]
        parts[name] = (vertices + position-initial, faces)
    return parts


def compare(candidate, time=TIME):
    source, _ = build()
    report = dict(schema="daedalus.web_target_raster.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), target=TARGET, time_s=time,
                  scope="Opaque static pose raster in a source-target crop. Perspective depth and "
                        "instance ownership at grid centers only; no shading, tracking or service result.")
    try:
        a, b = pose_parts(source, time), pose_parts(candidate, time)
        names = sorted(a.keys() | b.keys())
        labels = {name: i for i, name in enumerate(names)}
        rows = {}
        for view in VIEWS_USED:
            pa, pb = projected(a, VIEWS[view]), projected(b, VIEWS[view])
            if TARGET not in pa:
                raise ValueError("Missing source target")
            bounds = crop({TARGET: pa[TARGET]})
            da, la = raster(pa, bounds, labels)
            db, lb = raster(pb, bounds, labels)
            target = labels[TARGET]
            am, bm = la == target, lb == target
            paired = am & bm
            errors = np.abs(da[paired]-db[paired])*1000
            rows[view] = dict(source_target_cells=int(am.sum()), supplied_target_cells=int(bm.sum()),
                              lost_target_cells=int((am & ~bm).sum()),
                              gained_target_cells=int((~am & bm).sum()),
                              max_paired_depth_error_mm=float(errors.max()) if len(errors) else None,
                              source_crop_px=[v.tolist() for v in bounds])
        report.update(status="measured", views=rows)
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        report.update(status="unresolved", reason=str(exc))
    return report


def controls():
    source, _ = build()
    return dict(schema="daedalus.web_target_raster_controls.v1", identity=compare(source),
                omitted_pin=compare(remove_node(source, TARGET)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
