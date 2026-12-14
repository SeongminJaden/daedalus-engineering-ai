"""Identify profile changes hidden by subtracting the two outer force readings."""
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.measure_platen_compliance import reactions


def study(data):
    def read(key):
        return json.loads((data / f"workcell-web-400-{key}.json").read_text())

    anchor = next(r for r in read("force-matched")
                  if r["matched"] == "nominal" and r["contrast"] == "outer")
    center = anchor["center"]
    angle = anchor["source"]["angle_deg"]
    phases = read("phase-mixed")["neighbor_shifts_deg"]
    plan = read("phase-readback")
    settings = plan["settings"]
    base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"] == center)
    axes = np.array(read("roller-width")["axes_xy_m"])
    hulls, hashes = read("roller-hulls"),read("stiffness")
    keys = ("source","decoded")
    for k in keys:
        if hulls[k]["sha256"] != hashes[k]["sha256"]:
            raise ValueError("Profile archive mismatch")
    rows = []
    for bits in product((0,1),repeat=3):
        values = []
        for left,right in phases:
            lanes = []
            for i,shift in enumerate((left,0,right)):
                j = center+i-1
                pts = np.array(hulls[keys[bits[i]]]["xy_mm"][j])
                theta = np.radians(angle+base[i]+shift)
                c,s = np.cos(theta),np.sin(theta)
                lanes.append(pts @ [[c,s],[-s,c]]+1000*(axes[j]-axes[center]))
            values.append(reactions(lanes,settings["travel_mm"],
                                    stiffness_ratios=settings["stiffness_ratios"])["shares"])
        if not any(bits):
            source = np.array(values)
        delta = np.array(values)-source
        err = abs(delta[:,0]-delta[:,2])/4
        ambiguous = err <= anchor["channel_error"]
        idx = anchor["source"]["phase"]
        worst = int(np.argmax(np.where(ambiguous,abs(delta[:,1]),-1))) if ambiguous.any() else None
        rows.append(dict(web_rollers=[center+i-1 for i,b in enumerate(bits) if b],
                         anchor_forces=values[idx],anchor_middle_change=delta[idx,1],
                         anchor_outer_error=err[idx],outer_matches=int(ambiguous.sum()),
                         worst_phase=worst,
                         max_hidden_middle_change=None if worst is None else abs(delta[worst,1]),
                         worst_forces=None if worst is None else dict(source=source[worst].tolist(),
                                                                     mixed=values[worst]),
                         matching_phases=np.flatnonzero(ambiguous).tolist()))
    for row,k in ((rows[0],"source"),(rows[-1],"web")):
        np.testing.assert_allclose(row["anchor_forces"],anchor[k]["forces"],atol=1e-9,rtol=0)
    return dict(job=anchor["job"],center=center,angle_deg=angle,phase=idx,phase_count=len(phases),
                channel_error=anchor["channel_error"],rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
