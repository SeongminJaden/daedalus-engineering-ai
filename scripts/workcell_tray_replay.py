"""Replay one marker realization and translation across a complete tray."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_command_witness import ROOT, estimate, registration, select, study as witnesses

TARGETS = (1,3,4,5,7)


def replay(raw, visual, records, candidate):
    frame = registration(visual,candidate)
    markers = select(raw,visual,selector=lambda n,o,*_: dict(nominal=n,observed=o))
    indices = {}
    for group, _, _, commands in frame.trays:
        for j in range(len(commands)):
            indices[str(group), TARGETS[j//2], (0,2)[j%2]] = len(indices)
    rows = []
    for w in records:
        group, pair = w["tray"], w["markers"]
        data = markers[group]
        nominal = data["nominal"]
        observed = data["observed"][pair]+np.asarray(w["marker_offsets_um"])*1e-6
        center = nominal.mean(axis=0)
        def fit(p):
            return estimate(nominal[pair],observed,p)
        commands = center+fit(nominal[list(TARGETS)])-fit(center)
        ix = [indices[group,t,pair[0]] for t in TARGETS]
        motion = (commands-frame.commands[ix])*1e6+w["translation_um"]
        margins = (frame.slack[ix]-motion@frame.normals.T).min(axis=1)
        rows.append(dict(margins_um=margins.tolist(),
                         blocked=[t for t,m in zip(TARGETS,margins,strict=True) if m<=0]))
    return rows


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    report = witnesses(visual,candidate=candidate)
    records = report["records"]
    source = replay(raw,raw,records,True)
    exported = replay(raw,visual,records,candidate)
    rows = []
    for i,(w,a,b) in enumerate(zip(records,source,exported,strict=True)):
        if abs(w["replayed_um"]-b["margins_um"][TARGETS.index(w["target"])])>1e-7:
            raise ValueError("Original limiting target did not replay")
        rows.append(dict(witness_index=i,tray=w["tray"],target=w["target"],markers=w["markers"],
                         source=a,visual=b))
    return dict(schema="daedalus.workcell_tray_replay.v1", target_order=list(TARGETS),cases=rows,
                source_sha256=report["source_sha256"],visual_sha256=report["visual_sha256"],
                collision_sha256=report["collision_sha256"],matches_web_400=report["matches_web_400"],
                witness_schema=report["schema"],scope="Each row uses one visual witness for five "
                "commands on both geometries. Offsets are shared within the row. Rows are targeted "
                "perturbations and may repeat, so their counts do not estimate probabilities.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
