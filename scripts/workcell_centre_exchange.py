"""Exchange observed flange centres while keeping the synthetic offset and collision surface fixed."""
import argparse
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from scripts.workcell_paired_commands import ROOT, centres, fit, inputs


def exchange(keys, base, donor, target, evaluate):
    initial = evaluate(base)
    visible = [i for i in range(len(keys)) if i != target]
    def replace(indices):
        mixed = base.copy()
        mixed[list(indices)] = donor[list(indices)]
        return dict(sites=[keys[i] for i in indices], **evaluate(mixed))

    singles = [replace([i]) for i in visible]
    pairs = [replace(pair) for pair in combinations(visible, 2)]
    def summarize(rows):
        return dict(count=len(rows), flips=sum((r["gap_um"] > 0) != (initial["gap_um"] > 0) for r in rows),
                    rejection_changes=sum(r["drop"] != initial["drop"] for r in rows),
                    smallest=min(rows, key=lambda r: r["gap_um"]), largest=max(rows, key=lambda r: r["gap_um"]))

    failures = [r for r in pairs if initial["gap_um"] > 0 >= r["gap_um"]]
    return dict(initial=initial, singles=summarize(singles), pairs=summarize(pairs), individual=singles,
                newly_blocked_pairs=failures)


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, _, axes, normals, support = inputs(visual, candidate=candidate)
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    a, b = (centres(raw, keys) for raw in (source, visual))
    i, j = keys.index("bushing-0-6"), keys.index("bushing-0-3")

    def evaluate(measured):
        observed = measured.copy()
        observed[i, 1] -= 120e-6
        _, position, dropped = fit(nominal, observed, j, predictive=True)
        gap = (support - (position-axes[j]) @ normals.T).min() - .00998
        return dict(gap_um=float(gap*1e6), drop=None if dropped is None else keys[dropped])

    return dict(schema="daedalus.workcell_centre_exchange.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], target=keys[j], corrupt=keys[i],
                offset_xz_um=[0, -120], diameter_mm=19.96,
                visual_to_source=exchange(keys, a, b, j, evaluate),
                source_to_visual=exchange(keys, b, a, j, evaluate),
                scope="Replace one or two visible observations in the destination with donor centres. "
                      "Apply the offset after exchange. The command target is always hidden. "
                      "Synthetic measurement mixtures do not represent exported meshes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
