"""Compare axial entry on the source and two frozen profile reductions."""
import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np
import trimesh

from scripts.compare_bushing_triangle_counts import connect_meridians
from scripts.measure_bushing_entry_depth import entry_bracket


def compare(data):
    raw = (data/"bushing-web-415-radius-tradeoff.json").read_bytes()
    study = json.loads(raw)
    fit = (data/"bushing-web-415-step-fit.json").read_bytes()
    path = data/"isolated-bushing-415-source.glb"
    if (hashlib.sha256(fit).hexdigest()!=study["fit_sha256"] or
            hashlib.sha256(path.read_bytes()).hexdigest()!=json.loads(fit)["source_sha256"]):
        raise ValueError("Changed bushing reference")
    source = trimesh.load_scene(path,process=False).to_mesh()
    meshes = [source]
    for allowance in (0,1):
        choice = next(r for r in study["rows"] if r["contact_growth_um"]>allowance)
        indices = sorted(set(range(128))-set(choice["omitted"]))
        part = connect_meridians(source,indices)
        if len(part.faces)!=choice["triangles"]:
            raise ValueError("Unexpected profile count")
        meshes.extend((part,connect_meridians(source,indices,collapse=False)))
    rows = []
    half = study["half_width_um"]
    for mesh in meshes:
        for side,sign,top,bottom in (("top",1,.790,.743),("bottom",-1,-.743,-.790)):
            triangles = mesh.triangles*[1,sign,1]
            for offset in [(0,0),*product((-half,half),repeat=2)]:
                axis = np.array([.8,-.55])+np.array(offset)*1e-6
                for radius in (9980,9981,10480):
                    travel = entry_bracket(triangles,axis,radius/1000,top,bottom,tolerance=1e-8)
                    rows.append(dict(triangles=len(mesh.faces),side=side,offset_um=list(offset),
                                     radius_um=radius,travel_mm=travel))
    return dict(tradeoff_sha256=hashlib.sha256(raw).hexdigest(),start_gap_mm=3,stroke_mm=47,rows=rows)


if __name__=="__main__":
    print(json.dumps(compare(Path("docs/physical_ai")),indent=2,allow_nan=False))
