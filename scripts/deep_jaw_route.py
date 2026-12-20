"""Compare constant-X and translating rectangular probes on a registered XZ face."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import deep_jaw_passage as passage

compare = passage.bridge.compare
PARENT = "e9a2074d69ac499dad758fcf6b5c1201b11bab8612e669aebca2953e2004229b"


def openings(width, spans):
    end = 0.
    result = []
    for a,b in sorted(spans)+[(width,width)]:
        if a > end:
            result.append((end,a))
        end = max(end,b)
    return result


def route(width, boxes, probe_width, length):
    """Positive-clearance motion, monotone Z, arbitrary lateral speed, no rotation."""
    if not 0 < probe_width < width or not 0 < length < .006:
        raise ValueError("Expected a probe smaller than the field")
    # X denotes the probe's left edge, Z its axial center.
    xmax = width-probe_width
    obstacles = []
    for x0,x1,z0,z1 in boxes:
        if not (0 <= x0 < x1 <= width and -.003 < z0-length/2 < z1+length/2 < .003):
            raise ValueError("Invalid patch or obstructed start/end plane")
        obstacles.append((max(0.,x0-probe_width),min(xmax,x1),z0-length/2,z1+length/2))
    levels = sorted({-.003,.003,*(z for box in obstacles for z in box[2:])})
    straight = openings(xmax,[(a,b) for a,b,_,_ in obstacles])
    reachable = [(0.,xmax)]
    local = True
    for lo,hi in zip(levels,levels[1:]):
        free = openings(xmax,[(a,b) for a,b,c,d in obstacles if c < hi and d > lo])
        local &= bool(free)
        # Crossing each event requires a shared open interval on both sides.
        reachable = [(a,b) for a,b in free if any(max(a,l)<min(b,r) for l,r in reachable)]
    return dict(straight=bool(straight),movable=bool(reachable),all_open_slabs=local)


def study(directory):
    prior = json.loads(compare.model.checked(compare.ROOT/"workcell-deep-jaw-passage-v1.json",PARENT))
    compare.bundle(directory,verify=True)
    rows = []
    for w in (1,2):
        width = float(np.float32(w*1e-6))
        mesh = compare.decode((directory/f"jaw-{w}um.glb").read_bytes())
        control, = [r for r in prior["results"] if r["width_um"]==w and r["variant"]=="subdivision"]
        raw,_ = passage.bridge.variant(mesh,width,0.,0.)
        if compare.measure(raw) != control["metrics"]:
            raise ValueError("Subdivision control changed")
        for name,second in (("same_side",0.),("opposing",.5)):
            parts = [mesh.subdivide()]
            for x,z in ((0.,-.0005),(second,.0005)):
                patch = trimesh.creation.box(extents=[width/2,.0001,.0004])
                patch.apply_translation([width*(x+.25),.00005,z])
                parts.append(patch)
            data = trimesh.util.concatenate(parts).export(file_type="glb",include_normals=False)
            decoded = compare.decode(data)
            boxes = []
            for part in decoded.split(only_watertight=False,repair=False):
                if len(part.faces)==12 and part.bounds[0,1]==0:
                    (a,_,c),(b,_,d) = part.bounds.tolist()
                    boxes.append([a,b,c,d])
            if len(boxes)!=2:
                raise ValueError("Expected two isolated rectangular patch meshes")
            front = decoded.triangles[np.all(abs(decoded.triangles[:,:,1])<=1e-10,axis=1)]
            cases = [dict(length_mm=l,**route(width,boxes,width*.3,l/1000)) for l in (.4,.8)]
            rows.append(dict(width_um=w,variant=name,sha256=sha256(data).hexdigest(),patch_bounds_xmin_xmax_zmin_zmax_m=sorted(boxes),
                             local=passage.minima(front,width),probe_width_um=width*.3e6,results=cases))
    return dict(schema="daedalus.deep_jaw_route.v1",parent_sha256=PARENT,span_mm=prior["span_mm"],results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(study(parser.parse_args().directory),indent=2,sort_keys=True,allow_nan=False))
