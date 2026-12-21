"""Compare independent alternative deck rays between the 24 rollers of WEB 400."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import trimesh

from scripts import workcell_pin_centering as placement

gap = placement.gap
PARENT = "6f367de7805e0ae942dc648e693ac5deedf802455605e1192b616097c19fea63"


def load(path,digest):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Changed workcell")
    return trimesh.load_scene(path,process=False).dump()


def limits(meshes,center,width):
    parts,rollers,_ = gap.local_window(meshes,center)
    edges = []
    for name,m in sorted(rollers,key=lambda p:p[1].bounds[0,0]):
        point = gap.extrema(m.triangles,(3.5+width/2)/1000,center)
        rays = center+point+np.sign(point[0])*np.array([[-1e-6,0],[1e-6,0]])
        _,owners = gap.first_hits(parts,1,1,*rays.T)
        if owners.tolist()!=["bench",name] or abs(point[0])>=gap.LIMIT:
            raise ValueError("Unverified edge")
        edges.append(float(point[0]*1000))
    return edges


def study(directory):
    root = gap.fault.tilt.prior.ROOT
    raw = (root/"workcell-pin-centering-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=PARENT:
        raise ValueError("Changed baseline")
    label = json.loads((root/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    source = load(directory/"workcell.glb",label["source_sha256"])
    exported = load(directory/"workcell_glb.low.glb",label["export_sha256"])
    rows = []
    for index in range(23):
        center = np.array([(25+50*index)/1000,-.2])
        for width in (2.,2.95,3.):
            a,b = (limits(meshes,center,width) for meshes in (source,exported))
            result = placement.solve(max(a[0],b[0]),min(a[1],b[1]),3.5,width)
            rows.append(dict(left_roller=index,center_m=center.tolist(),source_edges_mm=a,export_edges_mm=b,**result))
    return dict(schema="daedalus.pin_backup.v1",parent_sha256=PARENT,cases=rows,
                scope="Adjacent roller gaps at nominal Z = -200 mm. Each X correction is shared "
                "between source and export. Strict clearance, independent ±3.5 mm X and Z shifts. "
                "Geometric availability only. References may share measurement bias.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
