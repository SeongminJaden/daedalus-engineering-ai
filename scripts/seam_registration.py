"""Perturb candidate camera registration while holding the zero-gap reference fixed."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.replay_seam_bundle import PIN, foreground, load_bundle, samples

OFFSETS = (-4, -2, -1.01, -.99, -.5, .5, .99, 1.01, 2, 4)


def study(directory):
    spec, meshes = load_bundle(directory)
    tolerance = spec["near_depth_um"] * 1e-6
    threshold = spec["minimum_change"]
    rows = []
    for view in spec["views"]:
        rays = samples(spec, view)
        plane = view["plane_y_m"]
        controls = [view["cases"][i] for i in (0, 2)]
        reference = foreground(meshes[controls[0]["file"]], rays, plane, tolerance)
        for axis, offsets in (("aligned", (0,)), ("x", OFFSETS), ("z", OFFSETS), ("depth", OFFSETS)):
            for um in offsets:
                delta = um * 1e-6
                coords = rays + [delta if axis == "x" else 0, delta if axis == "z" else 0]
                depth = plane + (delta if axis == "depth" else 0)
                images = [foreground(meshes[c["file"]], coords, depth, tolerance) for c in controls]
                peaks = [float(abs(im-reference).max()) for im in images]
                if axis == "aligned" and peaks != [c["sampled_fraction"] for c in controls]:
                    raise ValueError("Aligned replay mismatch")
                rows.append(dict(view=view["view_id"], axis=axis, offset_um=um,
                                 zero_peak=peaks[0], gap_peak=peaks[1],
                                 false_alarm=peaks[0] >= threshold, gap_flag=peaks[1] >= threshold,
                                 paired_peak=float(abs(images[1]-images[0]).max())))
    return dict(schema="daedalus.seam_registration.v1", manifest_sha256=PIN,
                threshold=threshold, near_depth_um=spec["near_depth_um"], results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory), indent=2, sort_keys=True, allow_nan=False))
