"""Recover labels of visible strands after one detection disappears without a placeholder."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.workcell_jacket_pair import ROOT
from scripts.workcell_jacket_scan import scan
from scripts.workcell_jacket_windows import sequence

SOURCE = "e1599034458705aa16eb60b76ef4151cb7412f3f428f2d0f967f11124e52ada5"


def samples(layout, z_mm, width):
    if not 2 <= width <= len(layout) or len(layout)!=len(z_mm):
        raise ValueError("Invalid nominal span")
    for start in range(len(layout)-width+1):
        for step in (1,-1):
            ids = list(range(start,start+width)[::step])
            for lost in range(width):
                visible = ids[:lost]+ids[lost+1:]
                code = "".join(layout[i] for i in visible)
                distances = np.abs(np.diff(z_mm[visible]))
                gaps = tuple(1 if d<13.5 else 2 for d in distances)
                labels = tuple(i%2 for i in visible)
                yield code, gaps, labels, lost in (0,width-1)


def evaluate(layout, z_mm, width):
    rows = list(samples(layout,z_mm,width))
    order, pitch = defaultdict(set), defaultdict(set)
    for code,gaps,labels,_ in rows:
        order[code].add(labels)
        pitch[code,gaps].add(labels)
    def summary(subset):
        return dict(views=len(subset),
                    order_only=sum(len(order[c])==1 for c,_,_,_ in subset),
                    with_pitch=sum(len(pitch[c,g])==1 for c,g,_,_ in subset))
    return dict(nominal_width=width,visible=width-1,all_views=summary(rows),
                interior=summary([row for row in rows if not row[-1]]),
                boundary=summary([row for row in rows if row[-1]]))


def study():
    raw = (ROOT/"workcell-jacket-confusion-v1.json").read_bytes()
    pair = (ROOT/"workcell-jacket-pair-v1.json").read_bytes()
    blob = (ROOT/"jacket-pair.glb").read_bytes()
    if (sha256(raw).hexdigest()!=SOURCE or sha256(pair).hexdigest()!=json.loads(raw)["source_sha256"]
            or sha256(blob).hexdigest()!=json.loads(pair)["fixture_sha256"]):
        raise ValueError("Unexpected control input")
    scene = trimesh.load_scene(BytesIO(blob),file_type="glb",process=False)
    centers = sorted((part.bounds[:,2].mean()*1000 for part in scene.dump()),reverse=True)
    if len(centers)!=8 or not np.allclose(np.diff(centers),-9,rtol=0,atol=1e-4):
        raise ValueError("Unexpected control pitch")
    hits = scan(scene,np.arange(5,200,5)/1000)
    colors = sequence(dict(hits,stations=39))
    layout = json.loads(raw)["layout"]
    if len(set(zip(layout,colors,strict=True)))!=len(set(colors)) or len(set(colors))!=len(set(layout)):
        raise ValueError("First-hit codes disagree with layout")
    return dict(schema="daedalus.jacket_deletion.v1",source_sha256=SOURCE,
                fixture_sha256=sha256(blob).hexdigest(),layout=layout,centers_mm=centers,
                scores=[evaluate(layout,np.array(centers),w) for w in range(2,9)],
                scope="One omitted detection per crop, no retained slot. All other colors exact. "
                      "Both directions. Accept only unanimous visible label vectors. The classifier "
                      "sees order alone or order and gaps split at 13.5 mm, without absolute position.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
