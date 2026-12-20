"""Bound the axial start positions that prevent a shared shift of two WEB 400 blades."""
from functools import lru_cache
from hashlib import sha256
import json

from scripts.workcell_jacket_witness import DATA, ROOT, surface_vertices, trimesh, screen, summarize

SOURCE = "4074a3b9756481d1f70aa8c0d90f835f12fdedaf551686ec1d5d0d119ed7515e"
LENGTH = 5.
WIDTH = 2.60


def partition(limit,start,end,tolerance=.001,*,length=LENGTH):
    """Bound sliding-window capacity by the union and intersection of all windows."""
    if not start<end or tolerance<=0 or length<=0:
        raise ValueError("Expected increasing interval and positive tolerance")
    result = []
    def visit(a,b):
        if limit(a,b+length)>WIDTH+1e-9:
            label = "clear"
        elif b<a+length and limit(b,a+length)<WIDTH-1e-9:
            label = "interference"
        elif b-a<=tolerance:
            label = "unresolved"
        else:
            mid = (a+b)/2
            visit(a,mid)
            visit(mid,b)
            return
        if result and result[-1]["status"]==label:
            result[-1]["end_mm"] = b
        else:
            result.append(dict(start_mm=a,end_mm=b,status=label))
    visit(start,end)
    return result


def placement(path,control):
    if sha256(path.read_bytes()).hexdigest()!=control["sha256"]:
        raise ValueError("Changed workcell")
    tracks = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
    @lru_cache(maxsize=512)
    def limit(a,b):
        extents = {}
        for i in (1,2,4,5):
            mesh = tracks[f"cable-{i}"]
            if a==b:
                z = trimesh.intersections.mesh_plane(mesh,[1,0,0],[a/1000,0,0])[:,:,2]*1000
            else:
                z = surface_vertices(mesh,[a/1000,b/1000])[:,2]*1000
            extents[i] = [float(z.min()),float(z.max())]
        return summarize([dict(gaps=screen(extents,(1,4)))])
    return limit


def capacity(path,control):
    report = placement(path,control)
    return lambda a,b:report(a,b)["translated_max_width_mm"]


def inspect(path,control):
    limit = capacity(path,control)
    if abs(limit(505.51,510.51)-control["translated_max_width_mm"])>1e-9:
        raise ValueError("Reference control changed")
    return dict(sha256=control["sha256"],bands=partition(limit,495.51,515.51),
                samples=[dict(start_mm=x,width_mm=limit(x,x+LENGTH)) for x in (504.51,505.41,505.51,505.61,506.51)])


def study():
    raw = (DATA/"workcell-jacket-witness-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Witness archive changed")
    prior = json.loads(raw)
    pair, = [r for r in prior["cases"] if r["blades"]==[1,4]]
    a,b = sorted(pair["witness_x_mm"])
    return dict(schema="daedalus.jacket_placement_band.v1",job=400,source_sha256=SOURCE,
                length_mm=LENGTH,width_mm=WIDTH,full_witness_start_mm=[b-LENGTH,a],
                source=inspect(DATA/"complex-workcell-001.glb",prior["control"]["source"]),
                export=inspect(ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb",prior["control"]["export"]),
                scope="Axial start positions for blades 1 and 4. Each placement admits its own common "
                      "Z shift. Unresolved regions include possible tangency. Local search only.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
