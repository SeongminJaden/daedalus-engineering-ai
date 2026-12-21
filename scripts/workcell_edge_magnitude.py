"""Evaluate frozen edge gates near and beyond nominal source radial clearance."""
import json
import numpy as np

from scripts.workcell_edge_direction import inputs, observations, read

PARENT = "2a28b79f3d282109a20ee8bc87d67ed55431ad352490cac89addd4e72e608aee"


def study():
    prior = json.loads(read("workcell-edge-direction-400.json", PARENT))
    digest, *args = inputs()
    if prior["source_sha256"] != digest:
        raise ValueError("Source differs")
    control = prior["rows"][0]
    limits = {k:v["limit_um"] for k,v in control["selected"].items()}
    baseline = control["baseline"]["limit_um"]
    rows = []
    for distance in (17,20,24):
        totals = {key:[dict(rigid=0,slip=0,contact_phases=0,contacts=0) for _ in range(4)]
                  for key in ("baseline","radial","x")}
        for ref in prior["rows"][1:]:
            shift = distance*complex(*ref["shift_xz_um"])/20
            for tray,case,error,hits in observations(ref["width_px"],shift,*args):
                base = abs(error)<=baseline
                masks = dict(baseline=base, radial=base & (abs(error)<=limits["radial"]),
                             x=base & (abs(error.real)<=limits["x"]))
                for key,mask in masks.items():
                    result = totals[key][tray]
                    result[case] += int(mask.sum())
                    result["contacts"] += int(hits[mask].sum())
                    result["contact_phases"] += int(np.count_nonzero(hits[mask]))
        if distance==20:
            for key,group in totals.items():
                for metric in ("rigid","slip","contacts"):
                    expected = sum((r["baseline"] if key=="baseline" else r["selected"][key])[metric]
                                   for r in prior["rows"][1:])
                    if sum(t[metric] for t in group)!=expected:
                        raise ValueError("Original sweep changed")
        rows.append(dict(distance_um=distance, trays=totals))
    return dict(schema="daedalus.workcell_edge_magnitude.v1", parent_sha256=PARENT,
                limits_um=limits, radial_prerequisite_um=baseline, rows=rows,
                scope="4096 px synthetic marker observations. Each tray has 24 directions and 256 phases "
                      "per direction for each motion. Rigid motions are clear. Contacts count individual pins.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
