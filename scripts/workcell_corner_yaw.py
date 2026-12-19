"""Isolate a deterministic four-corner yaw bias at matched translations."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_corner_bound import ROOT, classify, controls, evaluate, fit, replay, select, witnesses


def interpolate(observed, reference, fraction):
    relative = observed.T@reference
    angle = fraction*np.arctan2(relative[0,1],relative[0,0])
    c,s = np.cos(angle),np.sin(angle)
    return observed@np.array([[c,s],[-s,c]])


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    report = witnesses(visual,candidate=candidate)
    records = report["records"]
    trials = replay(raw,visual,[r for w in records for r in controls(w)],candidate)
    active = [i for i in range(len(records)) if classify(trials[4*i:4*i+4])["combined_only"]]
    selected = [records[i] for i in active]
    corners = [0,2,6,8]
    def angles(n,o,*_):
        return dict(rotation=fit(n[corners],o[corners])[0])
    refs = select(raw,raw,selector=angles)
    biases = {}
    cases = []
    for fraction in (0.,.25,.5,.75,1.):
        def correct(group,rotation):
            source = refs[group]["rotation"]
            relative = source.T@rotation
            biases[group] = float(np.arctan2(relative[0,1],relative[0,0])*1e6)
            return interpolate(rotation,source,fraction)
        rows = evaluate(raw,visual,selected,candidate,rotation_override=correct)
        cases.append(dict(correction_fraction=fraction,records=[
            dict(witness_index=i,tray=records[i]["tray"],minimum_um=[min(x["margins_um"]) for x in row])
            for i,row in zip(active,rows,strict=True)]))
    keys = ("source_sha256","visual_sha256","collision_sha256","matches_web_400")
    return dict(schema="daedalus.workcell_corner_yaw.v1",**{k:report[k] for k in keys},
                bias_urad=biases,corner_radii_um=[0,1,2,5],cases=cases,
                scope="Subtract a fixed fraction of the observed yaw offset from the source. "
                      "Keep visual marker spans, tray centers, collision facets and witness translations. "
                      "Retrospective source-informed correction. No claim of deployable calibration.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
