"""Compare projected flange circle centres and bounding boxes with matched observation masks."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

from scripts.workcell_axis_registration import bushing_name, evaluate, inputs, load
from scripts.workcell_hidden_tray import fold


def circle(points):
    """Unweighted algebraic fit on distinct XZ hull vertices, with free radius."""
    points = np.unique(np.asarray(points, dtype=float), axis=0)
    if (points.ndim != 2 or points.shape[1] != 2 or not np.isfinite(points).all()
            or len(points) < 3 or np.linalg.matrix_rank(points-points.mean(axis=0)) != 2):
        raise ValueError("Expected finite noncollinear planar points")
    hull = points[ConvexHull(points).vertices]
    middle = hull.mean(axis=0)
    xy = hull - middle
    matrix = np.column_stack((2*xy, np.ones(len(xy))))
    fit, _, rank, _ = np.linalg.lstsq(matrix, (xy**2).sum(axis=1), rcond=None)
    if rank != 3:
        raise ValueError("Cannot identify a circle")
    center = middle + fit[:2]
    radius = np.sqrt(fit[2] + fit[:2] @ fit[:2])
    residual = np.linalg.norm(hull-center, axis=1) - radius
    return center, dict(vertices=len(hull), radius_mm=float(radius*1e3),
                        rms_radial_residual_um=float(np.sqrt(np.mean(residual**2))*1e6))


def hidden(nominal, observed, groups, axes, normals, support):
    counts = []
    for target in sorted(set(groups)):
        commands = fold(nominal, observed, groups, target)
        gaps = (support - (commands - axes[groups == target]) @ normals.T).min(axis=2) - .00998
        counts.append(dict(tray=int(target), clear=int((gaps[0]>0).sum()),
                           always_clear=int((gaps>0).all(axis=0).sum())))
    return counts


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, boxes, groups, axes, normals, support = inputs(visual, candidate=candidate)
    meshes = {bushing_name(m):m for m in load(visual).dump()}
    fits = [circle(meshes[n].vertices[:, [0, 2]]) for n in keys]
    centers = np.array([c for c,_ in fits])
    methods = {}
    for label, observations in (("box", boxes), ("circle", centers)):
        scores = evaluate(keys, nominal, observations, nominal, groups, axes, normals, support)
        methods[label] = dict(direct=scores["visual"], other_35=scores["other_35"],
                              tray_other_8=scores["tray_other_8"],
                              hidden=hidden(nominal, observations, groups, axes, normals, support))
    return dict(schema="daedalus.workcell_flange_centers.v1", visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], collision_sha256=ref["collision_sha256"],
                source_sha256=ref["source_sha256"], diameter_mm=19.96, methods=methods,
                fits={n:row for n,(_,row) in zip(keys, fits, strict=True)},
                scope="Named mesh vertices in the workcell frame. No camera sampling. "
                      "Hidden targets contribute no centres to the transform.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
