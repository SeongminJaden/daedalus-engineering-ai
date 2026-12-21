"""Check the first-hit assumption behind placement recovery at pixel centers."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json

import numpy as np

from scripts import workcell_instance_labels as labels
from scripts.workcell_cable_dwell import archive

PARENT = "fd23141b8cfa9cc6ee9034f006f892dd16f58bbd353953f2bf5b8e6fd0962c27"
PHASES = np.array(list(product((np.arange(8)+.5)/8, repeat=2)))
PATCH = np.array(list(product((-1.,0.,1.), repeat=2)))


def offsets(coords,width):
    pitch = 1280/width
    origin = np.array([-65.,-800.])+PHASES[:,None,:]*pitch
    points = coords[:,None,None,:]+PATCH
    index = np.floor((points-origin)/pitch)
    return (origin+(index+.5)*pitch-coords[:,None,None,:]).reshape(len(coords),-1,2)


def study():
    prior = archive("workcell-instance-localization-v1.json",PARENT)
    manifest = archive("workcell-reuse-001.json",labels.PARENT)
    raw = (labels.ROOT/"workcell-reuse-001.glb").read_bytes()
    if sha256(raw).hexdigest()!=manifest["sha256"]:
        raise ValueError("Changed shared geometry")
    scene = labels.load(raw)
    sites = list(labels.sites())
    names = np.array([r[0] for r in sites])
    coords = np.array([r[1:] for r in sites])*1000
    widths = [400,401,480,640,960]
    rays = np.concatenate([offsets(coords,w) for w in widths],axis=1)
    _,hits = labels.sample(scene,points=sites,offsets=rays/1000)
    rows = []
    bounds = prior["cases"]["coordinates_and_mesh"]["rows"]
    for width,owners in zip(widths,np.split(hits,len(widths),axis=1),strict=True):
        ref, = [r for r in bounds if r["width_px"]==width]
        matched = (owners==names[:,None]).reshape(len(names),len(PHASES),len(PATCH))
        wrong = {name:dict(Counter(row[row!=name])) for name,row in zip(names,owners) if (row!=name).any()}
        robust = [n for n in names if n not in wrong and n not in ref["uncertified"]]
        rows.append(dict(width_px=width,queries=int(owners.size),wrong_hits=int((~matched).sum()),
                         wrong_by_site=wrong,all_hits_correct=len(names)-len(wrong),
                         worst_phase_sites=int(matched.all(axis=2).sum(axis=0).min()),
                         conditional_bound_and_all_hits=len(robust)))
    return dict(schema="daedalus.instance_pixels.v1",parent_sha256=PARENT,manifest_sha256=labels.PARENT,
                cases=rows,scope="Shared synthetic workcell, 1280 mm overhead span. Nine queries per "
                "site at 64 common grid phases. Repeated pixels count per query. Two pixels of "
                "localization error apply after label sampling only. No area filtering or sensor noise.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
