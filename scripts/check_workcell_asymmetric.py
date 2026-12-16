"""Count asymmetric barrel sampling masks and replay a minimum-change witness."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_workcell_contour import margin
from scripts.compare_bushing_triangle_counts import connect_meridians


def mask_counts(bits,indices):
    # Each retained meridian may move one source step either way. The
    # original gaps are at least three, so the cyclic ordering is unchanged.
    states = {0:(1,())}
    for index in indices:
        following = {}
        for mask,(count,path) in states.items():
            for delta in (0,-1,1):
                key = mask | bits[(index+delta)%len(bits)]
                candidate = path+(delta,)
                total,best = following.get(key,(0,candidate))
                if sum(map(abs,candidate))<sum(map(abs,best)):
                    best = candidate
                following[key] = total+count,best
        states = following
    return states


def compare(data):
    raw = (data/"workcell-web-400-fixed-rays.json").read_bytes()
    previous = json.loads((data/"workcell-web-400-contour-counts.json").read_text())
    path = data/"isolated-bushing-415-source.glb"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=json.loads((data/"bushing-web-415-context.json").read_text())["source"]["sha256"] or hashlib.sha256(raw).hexdigest()!=previous["ray_sha256"]:
        raise ValueError("Changed reference")
    mesh = trimesh.load_scene(path,process=False).to_mesh()
    rays = [r for r in json.loads(raw)["workcell.glb"]["rows"] if r["inset_um"]==25]
    ring = mesh.vertices.reshape(128,12,3)[:,6,[0,2]]
    bits = [0]*128
    for r in rays:
        t = np.deg2rad(r["azimuth"])
        projected = (ring-np.array(r["point_m"])[[0,2]])@[np.cos(t),np.sin(t)]
        sign = -1 if r["side"]=="left" else 1
        bits = [2*b+int(sign*x>=0) for b,x in zip(bits,projected,strict=True)]
    target = previous["rows"][0]["web_mask"]
    indices = np.arange(34)*128//34
    options = []
    for phase in range(128):
        states = mask_counts(bits,(indices+phase)%128)
        if int(target,2) in states:
            count,path_steps = states[int(target,2)]
            options.append((sum(map(abs,path_steps)),phase,path_steps,count,len(states)))
    if not options:
        raise ValueError("No matching phase")
    changes,phase,path_steps,count,distinct = min(options)
    indices = (indices+phase)%128
    part = connect_meridians(mesh,(indices+path_steps)%128)
    checks = [margin(part.triangles,np.array(r["point_m"]),r["azimuth"],r["side"]) for r in rays]
    actual = "".join("1" if r["depth_um"] is not None else "0" for r in checks)
    if actual!=target:
        raise ValueError("Triangle replay disagrees with the polygon prediction")
    return dict(source_sha256=digest,ray_sha256=previous["ray_sha256"],target=target,
                matching_phases=len(options),phase=phase,configurations_per_phase=3**34,matching_polygon_masks=count,
                distinct_masks=distinct,faces=len(part.faces),steps=list(path_steps),
                changes=changes,triangle_mask=actual,probes=checks)


if __name__=="__main__":
    print(json.dumps(compare(Path("docs/physical_ai")),indent=2,allow_nan=False))
