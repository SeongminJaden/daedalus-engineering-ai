"""Test translation-only and rigid registration when the target tray physically rotates."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_fit_components import ROOT, centres, components, inputs


def profile(nominal, observed, groups, axes, normals, support, angle_mrad):
    theta = angle_mrad * .001
    c, s = np.cos(theta), np.sin(theta)
    rotation = np.array([[c, s], [-s, c]])
    errors = {name: [] for name in ("global_shift", "global_rigid", "tray_shift", "tray_rigid")}
    for group in np.unique(groups):
        moved = groups == group
        pivot = nominal[moved].mean(axis=0)
        measured = observed.copy()
        measured[moved] = (observed[moved]-pivot) @ rotation + pivot
        for j in np.flatnonzero(moved):
            for scope, mask in (("global", np.ones(len(groups), dtype=bool)), ("tray", moved)):
                visible = mask & (np.arange(len(groups)) != j)
                shift, turn = components(nominal[visible], measured[visible], nominal[j])
                for mode, delta in (("shift", shift), ("rigid", shift+turn)):
                    # Bring the command back into the unrotated collision frame, including facet orientation.
                    local = (nominal[j]+delta-pivot) @ rotation.T + pivot
                    gap = (support - (local-axes[j]) @ normals.T).min() - .00998
                    errors[scope+"_"+mode].append(float(gap*1e6))
    return {name: dict(clear=sum(v > 0 for v in values), minimum_um=min(values),
                       gaps_um=values) for name, values in errors.items()}


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    if list(groups) != sorted(groups.tolist()):
        raise ValueError("Site order must group tray records")
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    pair = [centres(raw, keys) for raw in (source, visual)]
    cases = []
    for angle in (0, -.1, .1, -.25, .25, -.5, .5):
        rows = [profile(nominal, x, groups, axes, normals, support, angle) for x in pair]
        cases.append(dict(angle_mrad=angle, source=rows[0], visual=rows[1]))
    return dict(schema="daedalus.workcell_tray_motion.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96, site_order=keys,
                cases=cases, scope="Rotate only the target tray in XZ about its nominal centre, including its "
                "collision axes and facets. Pool nine held-out commands on each of four separate tray moves. "
                "No rejection, synthetic observation corruption or hardware motion.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
