"""Separate axial coverage and active blade positions in the WEB 400 separator check."""
from hashlib import sha256
from itertools import combinations
import json

from scripts.bound_workcell_cable_distance import surface_vertices
from scripts.workcell_jacket_blades import PAIRS, DATA, ROOT, trimesh, screen, summarize

LOCAL = "daaf44c58a52cd89d63865b39a702cd3189e5b55fc96d8f9f093588ed3c1bde8"
FULL = "d948817a600299caab82324c0ba607b73a6070f08d3c1059fa1850dc284b2e3e"
ALL = tuple(range(7))


def select(gaps,indices):
    chosen = [gaps[i] for i in indices]
    result = summarize([dict(gaps=chosen)])
    limits = {r["first_cable"]:r["shift_limits_mm"] for r in chosen}
    conflicts = []
    for i,j in combinations(indices,2):
        a,b = limits[i],limits[j]
        if min(a[1],b[1])-max(a[0],b[0])<2.60:
            conflicts.append([i,j])
    for n in range(len(indices),0,-1):
        feasible = [list(group) for group in combinations(indices,n)
                    if min(limits[i][1] for i in group)-max(limits[i][0] for i in group)>=2.60]
        if feasible:
            break
    return dict(largest_feasible_sets=feasible,indices=list(indices),width_mm=result["translated_max_width_mm"],
                shift_mm=result["best_shift_mm"],clearance_mm=result["widths"][0]["translated_clearance_mm"],
                conflicts=conflicts)


def inspect(path,prior):
    if sha256(path.read_bytes()).hexdigest()!=prior["sha256"]:
        raise ValueError("Changed workcell")
    tracks = {}
    for m in trimesh.load_scene(path,process=False).dump():
        name = m.metadata.get("name","")
        if name.startswith("cable-"):
            if name in tracks:
                raise ValueError("Duplicate jacket")
            tracks[name] = m
    rows = []
    for span in ((345.,347.5),(100.,1050.)):
        extents = []
        for i in range(8):
            z = surface_vertices(tracks[f"cable-{i}"],[x/1000 for x in span])[:,2]*1000
            extents.append([float(z.min()),float(z.max())])
        gaps = screen(extents,ALL)
        rows.append(dict(span_mm=span,gaps=gaps,subset=select(gaps,PAIRS),full=select(gaps,ALL)))
    if abs(rows[-1]["full"]["width_mm"]-prior["max_rigid_width_mm"])>1e-9:
        raise ValueError("Full-span control changed")
    return dict(sha256=prior["sha256"],rows=rows)


def study():
    def load(name,digest):
        raw = (DATA/name).read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Changed control")
        return json.loads(raw)
    local = load("workcell-jacket-blades-v1.json",LOCAL)
    full = load("workcell-web-400-cable-comb.json",FULL)
    report = dict(schema="daedalus.jacket_span.v1",job=400,source_sha256=[LOCAL,FULL],
                  scope="Rigid 2.60 mm blades on a 9 mm grid. Full-height projected extrema over "
                        "each clipped span. Each configuration permits one shared translation.")
    for key,path in (("source",DATA/"complex-workcell-001.glb"),
                     ("export",ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb")):
        report[key] = inspect(path,full[key])
        if local[key]["sha256"]!=full[key]["sha256"] or report[key]["rows"][0]["subset"]["width_mm"]>local[key]["translated_max_width_mm"]+1e-8:
            raise ValueError("Unexpected local control")
    return report


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
