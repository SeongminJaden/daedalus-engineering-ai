"""Compare equal and opposite angular errors from two corrected tray edges."""
import argparse
import json
from pathlib import Path

from scripts.workcell_edge_pair import ROOT, evaluate, observe, paired_choice, select


def decisions(edges, magnitude):
    return {mode:[paired_choice(edges,[s*magnitude,relation*s*magnitude])["paired"] for s in (-1,1)]
            for mode,relation in (("same",1),("opposite",-1))}


def study(visual, *, candidate=False):
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    sides = [select(source,visual,selector=observe,opposite=s) for s in (False,True)]
    choices = {g:[decisions([side[g] for side in sides],d) for d in (0,1,2,5)] for g in sides[0]}
    reference = evaluate(visual, candidate=candidate)
    control, = (c for c in reference["cases"] if c["limit_um"]==5)
    options = {r["tray"]:r["options"] for r in control["visual"]}
    rows = []
    for i,magnitude in enumerate((0,1,2,5)):
        for mode in ("same","opposite"):
            for j,sign in enumerate((-1,1)):
                if magnitude == 0 and (mode != "same" or j != 0):
                    continue
                selected = {g:cases[i][mode][j] for g,cases in choices.items()}
                scores = {g:options[g][choice] for g,choice in selected.items()}
                rows.append(dict(endpoint_um=sign*magnitude, relation=mode, choices=selected,
                                 always_clear=sum(r["always_clear"] for r in scores.values()),
                                 tray_minimum_um={g:r["minimum_um"] for g,r in scores.items()}))
    metadata = {k:reference[k] for k in ("source_sha256","visual_sha256","collision_sha256","matches_web_400","diameter_mm")}
    return dict(schema="daedalus.workcell_edge_correlation.v1", **metadata, cases=rows,
                scope="Each edge endpoint moves perpendicularly, opposite its partner. Signed disturbance "
                      "on the minimum-Z edge is repeated or reversed on the maximum-Z edge across all trays. "
                      "Clear counts cover both translation paths through 5 um. One unperturbed control.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
