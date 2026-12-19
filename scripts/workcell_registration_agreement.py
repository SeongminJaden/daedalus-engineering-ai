"""Audit both diagonal outcomes for each target when angular selection defers."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_edge_interval import ROOT, bound, evaluate, measure, select


def classify(options):
    margins = np.array([option["target_margins_um"] for option in options])
    if margins.shape != (2, 5) or not np.isfinite(margins).all():
        raise ValueError("Expected finite paired margins for five targets")
    count = (margins > 0).sum(axis=0)
    return {name: np.flatnonzero(count == i).tolist()
            for i, name in enumerate(("neither", "conflict", "both"))}


def study(visual, *, candidate=False):
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    scores = evaluate(visual, candidate=candidate)
    cases = []
    for label, data in (("source", source), ("visual", visual)):
        sides = [select(source, data, selector=measure, opposite=s) for s in (False, True)]
        for radius in (1, 5, 10):
            deferred = {g for g in sides[0] if bound([s[g] for s in sides], radius, radius)["ambiguous"]}
            for score in scores["cases"]:
                trays = {t["tray"]: classify(t["options"]) for t in score[label] if t["tray"] in deferred}
                if set(trays) != deferred:
                    raise ValueError("Tray names differ")
                counts = {key: sum(len(t[key]) for t in trays.values()) for key in ("both", "conflict", "neither")}
                cases.append(dict(scene=label, radius_um=radius, limit_um=score["limit_um"],
                                  counts=counts, deferred_trays=trays))
    meta = {k: scores[k] for k in ("source_sha256", "visual_sha256", "collision_sha256",
                                   "matches_web_400", "diameter_mm")}
    return dict(schema="daedalus.workcell_registration_agreement.v1", **meta, cases=cases,
                scope="Zero-based target positions within each deferred tray. A pass requires strictly "
                      "positive nominal clearance on both continuous translation paths. Uncertainty "
                      "affects selection only. Neither means neither registration guarantees clearance "
                      "throughout the paths. No fallback is selected.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
