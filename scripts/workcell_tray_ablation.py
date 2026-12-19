"""Hold each tray witness fixed while independently removing marker and translation errors."""
import argparse
import json
from pathlib import Path

from scripts.workcell_tray_replay import ROOT, TARGETS, replay, witnesses

MODES = ("baseline", "markers", "translation", "combined")


def controls(w):
    for mode in MODES:
        yield dict(w, marker_offsets_um=w["marker_offsets_um"] if mode in ("markers","combined") else [[0.,0.]]*2,
                   translation_um=w["translation_um"] if mode in ("translation","combined") else [0.,0.])


def classify(rows):
    base, markers, shift, both = (set(r["blocked"]) for r in rows)
    return dict(blocked={k:sorted(v) for k,v in zip(MODES,(base,markers,shift,both),strict=True)},
                combined_only=sorted(both-base-markers-shift), recovered=sorted(base-both))


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    report = witnesses(visual,candidate=candidate)
    records = report["records"]
    trials = [trial for w in records for trial in controls(w)]
    source = replay(raw,raw,trials,True)
    exported = replay(raw,visual,trials,candidate)
    cases = []
    for i,w in enumerate(records):
        block = slice(4*i,4*i+4)
        gap = exported[block][-1]["margins_um"][TARGETS.index(w["target"])]
        if abs(gap-w["replayed_um"])>1e-7:
            raise ValueError("Witness changed")
        cases.append(dict(witness_index=i,source=classify(source[block]),visual=classify(exported[block])))
    keys = ("source_sha256","visual_sha256","collision_sha256","matches_web_400")
    return dict(schema="daedalus.workcell_tray_ablation.v1",**{k:report[k] for k in keys},
                witness_schema=report["schema"], cases=cases,
                scope="Zero one or both perturbations without changing diagonal or reoptimizing. "
                      "Combined-only targets clear all three controls. Repeated witness rows are dependent.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
