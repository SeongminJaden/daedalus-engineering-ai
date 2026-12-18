"""Select a diagonal from observed length error before geometric evaluation."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_axis_registration import ROSTER, load
from scripts.workcell_diagonal_policy import study as evaluate
from scripts.workcell_frame_yaw import CHECK, ORIGIN, RADIUS, ROOT, alternate, centres, fit, invert


def choose(nominal, observed):
    pairs = np.array([[0, 8], [2, 6]])
    def lengths(points):
        delta = points[pairs[:,1]]-points[pairs[:,0]]
        result = np.linalg.norm(delta, axis=1)
        if not np.isfinite(result).all() or np.any(result <= 0):
            raise ValueError("Distinct finite corner markers required")
        return result
    errors = (lengths(observed)-lengths(nominal))*1e6
    return dict(signed_errors_um=errors.tolist(), choice=int(np.abs(errors).argmin()))


def select(source, visual):
    keys = sorted(ROSTER)
    design = load(source)
    nominal = np.array([design.geometry[k].bounds.mean(axis=0)[[0,2]] for k in keys])
    markers = np.stack((CHECK, ORIGIN + [.62*RADIUS, 0.]))
    observed = invert(alternate(centres(visual, keys)), fit(markers, alternate(markers)))
    groups = np.array([k.split("-")[1] for k in keys])
    return {str(g):choose(nominal[groups==g], observed[groups==g]) for g in np.unique(groups)}


def score(reference, decisions):
    cases = []
    for case in reference["cases"]:
        result = dict(limit_um=case["limit_um"])
        for label, choices in decisions.items():
            rows = case[label]
            indices = [choices[r["tray"]]["choice"] for r in rows]
            selected = [r["options"][i] for r,i in zip(rows,indices,strict=True)]
            result[label] = dict(always_clear=sum(x["always_clear"] for x in selected),
                                 minimum_um=min(x["minimum_um"] for x in selected),
                                 disagree=[r["tray"] for r,i in zip(rows,indices,strict=True) if i not in r["selected"]],
                                 geometric_clear=case[label+"_clear"])
        cases.append(result)
    return cases


def study(visual, *, candidate=False):
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    decisions = {k:select(source, raw) for k, raw in (("source",source),("visual",visual))}
    reference = evaluate(visual, candidate=candidate)
    cases = score(reference, decisions)
    metadata = {k:reference[k] for k in ("source_sha256","visual_sha256","collision_sha256","matches_web_400","diameter_mm")}
    return dict(schema="daedalus.workcell_length_rule.v1", **metadata, decisions=decisions, cases=cases,
                scope="Smallest absolute diagonal length residual from nominal and corrected visual markers. "
                      "Index zero denotes 0-8, index one denotes 2-6. Exact ties use zero. Collision information "
                      "enters only after selection. Bounds include zero translation and both directions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
