"""Replay the fixed barrel probes over cyclic profile sampling choices."""
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
import trimesh

from scripts.compare_bushing_triangle_counts import connect_meridians
from scripts.check_workcell_contour import margin


def compare(data):
    context = json.loads((data/"bushing-web-415-context.json").read_text())
    source = data/"isolated-bushing-415-source.glb"
    if hashlib.sha256(source.read_bytes()).hexdigest()!=context["source"]["sha256"]:
        raise ValueError("Changed bushing")
    raw = (data/"workcell-web-400-fixed-rays.json").read_bytes()
    reference = json.loads((data/"workcell-web-400-contour.json").read_text())
    if hashlib.sha256(raw).hexdigest()!=reference["ray_sha256"]:
        raise ValueError("Changed probes")
    rays = [r for r in json.loads(raw)["workcell.glb"]["rows"] if r["inset_um"]==25]
    mesh = trimesh.load_scene(source,process=False).to_mesh()
    rows = []
    for name in ("workcell","isolated"):
        count = context[name]["triangles"]
        sectors = (count+2)//24
        indices = np.arange(sectors)*128//sectors
        observed = [r for r in reference["rows"] if r["model"]==name]
        masks = []
        variants = {}
        for phase in range(128):
            part = connect_meridians(mesh,(indices+phase)%128)
            if len(part.faces)!=count:
                raise ValueError("Profile face count mismatch")
            mask = "".join("1" if margin(part.triangles,np.array(r["point_m"]),
                           r["azimuth"],r["side"])["depth_um"] is not None else "0" for r in rays)
            masks.append(mask)
            variants.setdefault(mask,phase)
        actual = "".join("1" if r["depth_um"] is not None else "0" for r in observed)
        rows.append(dict(first_phase_by_mask=variants,model=name,triangles=count,web_mask=actual,phase_zero=masks[0],
                         matching_phases=masks.count(actual),hit_histogram=dict(sorted(Counter(
                             str(m.count("1")) for m in masks).items())),masks=masks))
    return dict(ray_sha256=reference["ray_sha256"],rows=rows)


if __name__=="__main__":
    print(json.dumps(compare(Path("docs/physical_ai")),indent=2))
