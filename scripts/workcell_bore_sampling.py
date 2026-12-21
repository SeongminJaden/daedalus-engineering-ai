"""Compare uniform rim samples against full pin entry for all WEB 400 bushings."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts.workcell_bore_azimuth import contact,prior
from scripts.measure_roller_visibility import first_hits

PARENT = "7c377c60f676cfbb5a9b1134baafbbd3df1a8e54ab9f8b3a57276cea1318e780"
COUNTS = (8,16,32,64,128,256,512,1024,2048,4096)
LIMIT = .05


def phase_test(depths,n,bracket):
    if len(depths)%n or np.isnan(depths).any():
        raise ValueError("Expected nested sampling with infinite depth for a miss")
    first = depths.reshape(n,-1).min(axis=0)
    if first.min()<bracket[0]-1e-8:
        raise ValueError("Rim hit precedes full sweep")
    errors = first-bracket[0]
    worst = int(errors.argmax())
    return dict(phases=len(first),passes=int((errors<=LIMIT).sum()),
                misses=int(np.isinf(first).sum()),worst_phase_index=worst,
                worst_upper_mm=float(errors[worst]) if np.isfinite(errors[worst]) else None)


def study(export):
    anchor = prior.pixels.archive("workcell-bore-azimuth-v1.json",PARENT)
    pin = prior.pixels.archive("workcell-pin-visibility-400.json",prior.PIN)
    src = (prior.pixels.labels.ROOT/"complex-workcell-001.glb").read_bytes()
    raw = export.read_bytes()
    if sha256(src).hexdigest()!=pin["source_sha256"] or sha256(raw).hexdigest()!=pin["candidate_sha256"]:
        raise ValueError("Changed workcell")
    source = prior.pixels.labels.load(src)
    radius = pin["pin_diameter_mm"]/2
    theta = np.arange(COUNTS[-1])*2*np.pi/COUNTS[-1]
    rim = np.column_stack((np.cos(theta),np.sin(theta)))*radius/1000
    cases = {}
    for mesh in prior.pixels.labels.load(raw).dump():
        name = prior.bushing_name(mesh)
        if name not in pin["gaps_um"]:
            continue
        if name in cases:
            raise ValueError("Duplicate bushing")
        box = prior.bounds(source,name)
        axis = box.mean(axis=0)[[0,2]]
        exact = contact(mesh.triangles,axis,radius,box[1,1],box[0,1])
        if name==prior.SITE and not np.allclose(exact["depth_mm"],anchor["full"]["depth_mm"],rtol=0,atol=1e-8):
            raise ValueError("Changed reference depth")
        y,_ = first_hits([(name,mesh)],1,1,*(axis+rim).T)
        depths = (box[1,1]-y)*1000
        cases[name] = dict(contact=exact,layouts={str(n):phase_test(depths,n,exact["depth_mm"]) for n in COUNTS})
    if set(cases)!=set(pin["gaps_um"]):
        raise ValueError("Incomplete roster")
    summary = {}
    for n in COUNTS:
        layouts = {k:c["layouts"][str(n)] for k,c in cases.items()}
        summary[str(n)] = dict(all_phases_pass=sum(v["passes"]==v["phases"] for v in layouts.values()),
                               missed_phases=sum(v["misses"] for v in layouts.values()),
                               worst_site=max(layouts,key=lambda k:layouts[k]["worst_upper_mm"]
                                              if layouts[k]["worst_upper_mm"] is not None else np.inf))
    return dict(schema="daedalus.bore_sampling.v1",parent_sha256=PARENT,pin_sha256=prior.PIN,
                target_mm=LIMIT,summary=summary,cases=cases,
                scope="Isolated export surfaces at original axes. Every distinct phase on a "
                "4096-angle lattice. A pass requires an upper error bound of at most 0.05 mm. "
                "No guarantee between phases or for other assets.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False,sort_keys=True))
