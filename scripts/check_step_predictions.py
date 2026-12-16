"""Predict four held-out step changes per bushing using the two opposing pairs."""
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.check_workcell_steps import study


def compare(root,data):
    keys = ("steps","opposite-steps","perpendicular-steps","cross-steps")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    a,b,c,d = map(json.loads,raw.values())
    if (a["inputs"]!=c["inputs"] or b["inputs"]!=dict(a["inputs"],steps=hashes["steps"])
            or d["inputs"]!={**a["inputs"],**{k:hashes[k] for k in keys[1:3]}}):
        raise ValueError("Changed training inputs")
    angles = [45,135,225,315]
    tests = [study(root,data,angle=t) for t in angles]
    if any(r["inputs"]!=a["inputs"] or r["pitch_um"]!=a["pitch_um"] or r["n"]!=a["n"] for r in tests):
        raise ValueError("Changed camera inputs")
    rows = []
    for group in zip(*(r["rows"] for r in (a,b,c,d,*tests)),strict=True):
        if len({r["site"] for r in group})!=1:
            raise ValueError("Mismatched site")
        x,y,u,v = [r["step_change_um"] for r in group[:4]]
        t = np.deg2rad(angles)
        predicted = (x+y+u+v)/4 + (x-y)*np.cos(t)/2 + (u-v)*np.sin(t)/2
        observed = [r["step_change_um"] for r in group[4:]]
        rows.append(dict(site=group[0]["site"],predicted_um=predicted.tolist(),observed_um=observed,
                         error_um=(observed-predicted).tolist()))
    return dict(inputs=hashes,angles_deg=angles,rows=rows)


if __name__=="__main__":
    print(json.dumps(compare(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
