"""Sample the job 400 clearance witness with the overhead pin inspection camera."""
import hashlib
from itertools import product
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import depth_map
from scripts.measure_workcell_pin_depth_map import local_parts


def study(root, data):
    keys = ("surfaces", "route-witness", "diagonal")
    raw = {k: (data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k: hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    surfaces, route, manifest = map(json.loads, raw.values())
    if any(surfaces["inputs"][k] != hashes[k] for k in keys[1:]):
        raise ValueError("Changed surface inputs")
    target = route["target"]
    vertex = (np.array(route["vertex_um"])+[870000,787000,-620000])*1e-6
    parts = {}
    for name,digest in manifest["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Changed mesh")
        scene = trimesh.load_scene(path, process=False)
        parts[name] = local_parts(scene, vertex[[0,2]], np.array([.01225,.00825]))
    rows = []
    for dx,dz in product(range(0,500,125),repeat=2):
        center = vertex + np.array([dx,0,dz])*1e-6
        def render(name):
            y,owner = depth_map(parts[name],center,1,1,pitch=.0005,resolution=(48,32))
            return y,owner == target
        source,a = render("workcell.glb")
        decoded,b = render("decoded.glb")
        u = (np.arange(48)+.5-24)*500+dx
        v = (16-np.arange(32)-.5)*500+dz
        roi = u[None,:]**2 + v[:,None]**2 <= 2000**2
        common = roi & a & b
        if not common.any():
            raise ValueError("No common bushing returns")
        cap = common & (abs(source-.787)<1e-7)
        rise = (decoded[cap]-source[cap])*1e6
        change = (decoded[common]-source[common])*1e6
        i,j = np.argwhere(common)[change.argmax()]
        rows.append(dict(phase_um=[dx,dz],rays=int(roi.sum()),common=int(common.sum()),
                         maximum_rise_um=float(change.max()),at_xz_um=[float(u[j]),float(v[i])],
                         source_cap_rays=int(cap.sum()),cap_max_um=float(rise.max()),
                         cap_above_500_um=int((rise>500).sum()),above_500_um=int((change>500).sum())))
    return dict(inputs=hashes,target=target,vertex_m=vertex.tolist(),pitch_um=500,
                resolution=[48,32],radius_um=2000,rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
