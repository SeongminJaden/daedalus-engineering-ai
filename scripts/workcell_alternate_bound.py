"""Test a second diagonal at the unchanged translation of an observed failure."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_command_bound import measure, projection, registration, select
from scripts.workcell_tray_ablation import ROOT, TARGETS, classify, controls, replay, witnesses


def alternatives(raw, visual, records, candidate):
    frame = registration(visual,candidate)
    observed = select(raw,visual,selector=measure)
    trays = {}
    start = 0
    for group,center,_,commands in frame.trays:
        trays[str(group)] = (start,center)
        start += len(commands)
    rows = []
    for w in records:
        group = w["tray"]
        start,center = trays[group]
        parity = 1-([0,8],[2,6]).index(w["markers"])
        span = observed[group]["diagonal_um"][parity]
        shift = frame.normals@w["translation_um"]
        ix = range(start+parity,start+2*len(TARGETS),2)
        results = []
        for radius in (0.,1.,2.,5.):
            margins = []
            for i in ix:
                lever = (frame.commands[i]-center)*1e6
                motion = projection(lever,frame.normals,span,radius)
                margins.append(float((frame.slack[i]-shift-motion).min()))
            results.append(dict(radius_um=radius,margins_um=margins,tray_clear=min(margins)>0))
        rows.append(results)
    return rows


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    report = witnesses(visual,candidate=candidate)
    records = report["records"]
    trials = replay(raw,visual,[r for w in records for r in controls(w)],candidate)
    source = alternatives(raw,raw,records,True)
    exported = alternatives(raw,visual,records,candidate)
    cases = []
    for i,w in enumerate(records):
        hits = classify(trials[4*i:4*i+4])["combined_only"]
        if hits:
            cases.append(dict(witness_index=i,tray=w["tray"],affected=hits,
                              alternate=[2,6] if w["markers"]==[0,8] else [0,8],
                              source=source[i],visual=exported[i]))
    keys = ("source_sha256","visual_sha256","collision_sha256","matches_web_400")
    return dict(schema="daedalus.workcell_alternate_bound.v1",**{k:report[k] for k in keys},
                cases=cases,target_order=list(TARGETS),witness_schema=report["schema"],
                scope="Only combined-only witnesses. Keep the full translation, replace the marker pair "
                      "and allow independent disks around its corrected endpoints. Positive minimum "
                      "required for every target to guarantee clearance for the tray.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
