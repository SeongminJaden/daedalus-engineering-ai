"""Bound independent pivot observation error for each tray-local orientation estimate."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_hybrid import ROOT, centres, inputs, rigid


def profile(nominal, observed, groups, axes, normals, support):
    result = []
    budgets = []
    for j, group in enumerate(groups):
        tray = groups == group
        near = tray & (np.arange(len(groups)) != j)
        pivot = nominal[tray].mean(axis=0)
        rotation, _ = rigid(nominal[near], observed[near])
        arm = nominal[j]-pivot
        # Bound the rotational chord by the available nominal slack after pivot error.
        nominal_gap = (support - (nominal[j]-axes[j]) @ normals.T).min() - .00998
        radius = np.linalg.norm(arm)
        if radius > 1e-10:
            budgets.append([float(2e3*np.arcsin(np.clip((nominal_gap-e*1e-6)/(2*radius), 0, 1)))
                            for e in (0, 5, 10, 15)])
        position = arm @ rotation + pivot
        slack = support - (position-axes[j]) @ normals.T - .00998
        worst = int(slack.argmin())
        result.append(dict(radius_mm=float(np.linalg.norm(arm)*1e3),
                           rotation_error_mrad=float(np.arctan2(rotation[0, 1], rotation[0, 0])*1e3),
                           signed_margin_um=float(slack[worst]*1e6),
                           limiting_normal_xz=normals[worst].tolist()))
    margins = np.array([r["signed_margin_um"] for r in result])
    return dict(sufficient_angle_bounds_mrad=dict(zip(("pivot_0um", "pivot_5um", "pivot_10um", "pivot_15um"),
                                                       np.min(budgets, axis=0).tolist(), strict=True)),
                sites=result, minimum_um=float(margins.min()), guaranteed_clear=[
        dict(pivot_error_bound_um=e, count=int((margins > e).sum())) for e in (0, 1, 2, 5, 10, 15, 20)])


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    if not np.allclose(np.linalg.norm(normals, axis=1), 1., atol=1e-12, rtol=0):
        raise ValueError("Pivot bound requires unit facet normals")
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    a, b = [profile(nominal, centres(raw, keys), groups, axes, normals, support) for raw in (source, visual)]
    return dict(schema="daedalus.workcell_pivot.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96, site_order=keys,
                source=a, visual=b, scope="Synthetic independent tray pivot. The orientation estimate uses "
                "eight neighbours without the target. A Euclidean pivot error bound must be strictly less "
                "than the smallest signed facet margin for guaranteed clearance. No sensor measurements.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
