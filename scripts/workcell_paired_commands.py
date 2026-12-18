"""Compare the same corrupted observation and target across source and exported flange centres."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_axis_registration import ROOT, inputs, rigid
from scripts.workcell_registration_outlier import CUTOFF_M, DIRECTIONS, fit, bushing_name, circle, load


def centres(raw, keys):
    meshes = {bushing_name(m): m for m in load(raw).dump()}
    return np.array([circle(meshes[n].vertices[:, [0, 2]])[0] for n in keys])


def replay(nominal, measured, target, drop):
    keep = np.arange(len(nominal)) != target
    if drop is not None:
        keep[drop] = False
    rotation, shift = rigid(nominal[keep], measured[keep])
    return nominal[target] @ rotation + shift


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, _, axes, normals, support = inputs(visual, candidate=candidate)
    source = (ROOT/'complex-workcell-001.glb').read_bytes()
    original, exported = (centres(raw, keys) for raw in (source, visual))
    counts = dict(both_clear=0, source_only_blocked=0, visual_only_blocked=0, both_blocked=0)
    changes = []
    switches = fixed_losses = fixed_gains = 0
    for i, site in enumerate(keys):
        for direction in DIRECTIONS:
            pair = np.stack((original, exported))
            pair[:, i] += np.array(direction)*CUTOFF_M
            for j, target in enumerate(keys):
                def gap(position):
                    return float(((support - (position-axes[j]) @ normals.T).min() - .00998)*1e6)
                (_, a, u), (_, b, v) = (fit(nominal, obs, j, predictive=True) for obs in pair)
                switches += int(u != v)
                x, y = gap(a), gap(b)
                z = y if u == v else gap(replay(nominal, pair[1], j, u))
                fixed_losses += int(x > 0 >= z)
                fixed_gains += int(z > 0 >= x)
                if (x > 0) == (y > 0):
                    counts["both_clear" if x > 0 else "both_blocked"] += 1
                    continue
                counts["visual_only_blocked" if x > 0 else "source_only_blocked"] += 1
                changes.append(dict(corrupt=site, direction_xz=direction, target=target,
                                    source_gap_um=x, visual_gap_um=y, visual_with_source_mask_um=z,
                                    source_drop=None if u is None else keys[u],
                                    visual_drop=None if v is None else keys[v]))
    return dict(schema="daedalus.workcell_paired_commands.v1", visual_sha256=digest,
                matches_web_400=digest == ref['visual_sha256'], source_sha256=sha256(source).hexdigest(),
                collision_sha256=ref['collision_sha256'], offset_um=CUTOFF_M*1e6, diameter_mm=19.96,
                commands=sum(counts.values()), counts=counts, different_masks=switches,
                fixed_mask_losses=fixed_losses, fixed_mask_gains=fixed_gains,
                flips_persisting_with_source_mask=sum((r['source_gap_um'] > 0) !=
                    (r['visual_with_source_mask_um'] > 0) for r in changes), changes=changes,
                scope="Synthetic offsets at the rejection threshold. The counterfactual reuses the source rejection "
                      "decision on visual centres for all commands. No physical insertion.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
