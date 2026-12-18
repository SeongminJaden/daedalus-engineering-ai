"""Resolve the observed bushing 0-6 rejection and target 0-3 gap transitions."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_paired_commands import ROOT, CUTOFF_M, centres, fit, inputs, replay


def transitions(sample, grid):
    """Bracket changes visible on the supplied grid, retaining both sides of jumps."""
    rows = [sample(x) for x in grid]
    changes = []
    for key in ("clear", "drop"):
        for a, b in zip(rows, rows[1:]):
            if a[key] == b[key]:
                continue
            while b["offset_um"]-a["offset_um"] > 1e-5:
                mid = sample((a["offset_um"]+b["offset_um"])/2)
                if mid[key] == a[key]:
                    a = mid
                else:
                    b = mid
            changes.append(dict(field=key, before=a, after=b))
    return sorted(changes, key=lambda item: item["before"]["offset_um"])


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, _, axes, normals, support = inputs(visual, candidate=candidate)
    i, j = keys.index("bushing-0-6"), keys.index("bushing-0-3")
    source = (ROOT/"complex-workcell-001.glb").read_bytes()

    def profile(raw):
        original = centres(raw, keys)
        anchor = replay(nominal, original, j, i)
        def gap(position):
            return float(((support-(position-axes[j]) @ normals.T).min()-.00998)*1e6)

        def sample(offset):
            observed = original.copy()
            observed[i, 1] -= offset*1e-6
            initial, filtered, drop = fit(nominal, observed, j, predictive=True)
            value = gap(filtered)
            return dict(offset_um=offset, drop=None if drop is None else keys[drop],
                        clear=value > 0, gap_um=value, unfiltered_gap_um=gap(initial))

        return dict(changes=transitions(sample, range(401)), at_cutoff=sample(CUTOFF_M*1e6),
                    probes=[sample(120), sample(265)], forced_exclusion_gap_um=gap(anchor), start=sample(0), end=sample(400))

    return dict(schema="daedalus.workcell_transition.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], corrupt=keys[i], target=keys[j],
                direction_xz=[0, -1], diameter_mm=19.96, cutoff_um=CUTOFF_M*1e6,
                source=profile(source), visual=profile(visual),
                scope="Synthetic offsets from 0 to 400 micrometres. Bisect changes detected on a one-micrometre "
                      "grid. Narrower intervals may be missed. Bracket widths describe numerical precision only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
