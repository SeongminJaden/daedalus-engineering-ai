"""Separate centroid translation and rotation about it for a held-out pin command."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_axis_registration import rigid
from scripts.workcell_paired_commands import ROOT, centres, inputs


def components(a, b, target):
    rotation, shift = rigid(a, b)
    translation = b.mean(axis=0)-a.mean(axis=0)
    turn = (target-a.mean(axis=0)) @ (rotation-np.eye(2))
    if not np.allclose(target+translation+turn, target @ rotation + shift, atol=1e-12, rtol=0):
        raise ValueError("Inconsistent command decomposition")
    return translation, turn


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    a, b = (centres(raw, keys) for raw in (source, visual))
    i, j = keys.index("bushing-0-6"), keys.index("bushing-0-3")
    pair = [keys.index(k) for k in ("bushing-0-2", "bushing-1-7")]
    mixed = a.copy()
    mixed[pair] = b[pair]
    target = nominal[j]

    def gap(delta):
        return float(((support - (target + delta - axes[j]) @ normals.T).min() - .00998)*1e6)

    def panel(mask):
        visible = mask & (np.arange(len(keys)) != j)
        def estimate(raw):
            observations = raw.copy()
            observations[i, 1] -= .00012
            return components(nominal[visible], observations[visible], target)

        base_t, base_r = estimate(a)
        def evaluate(raw):
            t, r = estimate(raw)
            return dict(centroid_shift_um=(t*1e6).tolist(), turn_at_target_um=(r*1e6).tolist(),
                        gap_um=gap(t+r), centroid_only_gap_um=gap(t),
                        new_shift_source_turn_gap_um=gap(t+base_r),
                        source_shift_new_turn_gap_um=gap(base_t+r))
        return dict(visible=[k for k, keep in zip(keys, visible) if keep],
                    source=evaluate(a), mixed=evaluate(mixed), visual=evaluate(b))

    return dict(schema="daedalus.workcell_fit_components.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], target=keys[j], corrupt=keys[i],
                replacements=[keys[k] for k in pair], offset_xz_um=[0, -120], diameter_mm=19.96,
                global_fit=panel(np.ones(len(keys), dtype=bool)), tray_fit=panel(groups == groups[j]),
                scope="Fixed visible sets without rejection. Each fit rotates around its own nominal centroid. "
                      "Hybrid gaps exchange either centroid shift or rotational displacement with the source. "
                      "All offsets and centre substitutions are synthetic.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
