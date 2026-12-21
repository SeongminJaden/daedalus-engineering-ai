"""Pair source and export edge references with identical native insertion commands."""
import json
import numpy as np

from scripts.workcell_edge_direction import inputs, observations, read
from scripts.workcell_tray_calibration import RINGS, references

PARENT = "96e9baca27ccf53a23ff26b402c805c433f07edd49d57d3952bebefbd3527418"


def study():
    previous = json.loads(read("workcell-edge-magnitude-400.json",PARENT))
    rings = json.loads(read("workcell-ring-center-400.json",RINGS))
    digest, source, names, arms, export = inputs()
    if rings["source_sha256"] != digest:
        raise ValueError("Source mismatch")
    limit = previous["limits_um"]["radial"]
    expected, = [r["trays"]["radial"] for r in previous["rows"] if r["distance_um"]==17]
    centres = {(r["scene"],r["method"],r["name"]):np.array(r["offset_xz_m"]) for r in rings["rows"]}
    shifts = np.array([centres["source","inner",n]-centres["source","box",n] for n in names])
    native = [complex(*references(t)["edge_raw"]) for t in shifts.reshape(4,9,2)*1e6]
    rows = []
    for i in range(4):
        rows.append(dict(tray=i, source_bias_um=[native[i].real,native[i].imag],
                         export_bias_um=[export[i].real,export[i].imag],
                         scores={k:dict(rigid=0,slip=0,contacts=0,contact_phases=0)
                                 for k in ("source","export","ideal_centre_export")}))
    margins = dict(rigid=[],slip=[])
    for angle in range(0,360,15):
        shift = 17*complex(np.round(np.exp(1j*np.deg2rad(angle)),14))
        for tray,case,residual,hits in observations(4096,shift,source,names,arms,[0j]*4):
            ideal = shift if case=="slip" else 0j
            distances = dict(source=abs(residual-native[tray]), export=abs(residual-export[tray]),
                             ideal_centre_export=np.full(len(hits),abs(ideal-export[tray])))
            margins[case].append(float(np.min((limit-distances["source"])*(1 if case=="rigid" else -1))))
            for name,dist in distances.items():
                accepted = dist<=limit
                score = rows[tray]["scores"][name]
                score[case] += int(accepted.sum())
                score["contacts"] += int(hits[accepted].sum())
                score["contact_phases"] += int(np.count_nonzero(hits[accepted]))
    if [r["scores"]["export"] for r in rows] != expected:
        raise ValueError("Different archived phase decisions")
    return dict(schema="daedalus.workcell_edge_reference.v1", parent_sha256=PARENT,
                rings_sha256=RINGS, limit_um=limit, rows=rows,
                minimum_source_decision_margin_um={k:min(v) for k,v in margins.items()},
                scope="17 µm shift, 24 angles, 256 phases, 4096 px. Source inner fits and export inner "
                      "fits use four edge midpoints. Ideal centre replaces the camera estimate only in "
                      "the agreement test. All commands and contacts use the same simulated observations.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
