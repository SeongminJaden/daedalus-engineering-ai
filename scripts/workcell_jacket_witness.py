"""Shortest axial spans retaining the full magnitude of WEB 400 separator conflicts."""
from hashlib import sha256
import json


from scripts.workcell_jacket_blades import screen, summarize
from scripts.workcell_jacket_span import DATA, ROOT, trimesh, surface_vertices

SOURCE = "4f7dc40d4f4c6ce47c9cba1ad0248e0792b0f641f10b5eeca738e0350f87bdaa"


def loci(mesh,span,maximum):
    points = surface_vertices(mesh,span)
    z = (max if maximum else min)(points[:,2])
    # Include flat edges and faces, not just individual extreme vertices.
    intervals = [(float(x),float(x)) for x in points[points[:,2]==z,0]]
    for edge in mesh.vertices[mesh.edges_unique]:
        if edge[0,2]==edge[1,2]==z:
            a,b = sorted(edge[:,0])
            if a<=span[1] and b>=span[0]:
                intervals.append((max(a,span[0]),min(b,span[1])))
    merged = []
    for a,b in sorted(intervals):
        if merged and a<=merged[-1][1]:
            merged[-1][1]=max(b,merged[-1][1])
        else:
            merged.append([a,b])
    return float(z*1000),[[float(a*1000),float(b*1000)] for a,b in merged]


def closest(left,right):
    choices = []
    for a,b in left:
        for c,d in right:
            x,y = min(b,max(a,c)),min(d,max(c,a))
            choices.append((abs(x-y),x,y))
    return min(choices)


def study():
    raw = (DATA/"workcell-jacket-span-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Span archive changed")
    archive = json.loads(raw)
    prior = archive["export"]
    path = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb"
    if sha256(path.read_bytes()).hexdigest()!=prior["sha256"]:
        raise ValueError("Mesh changed")
    meshes = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
    long = prior["rows"][1]
    span = [x/1000 for x in long["span_mm"]]
    cases = []
    for pair in long["full"]["conflicts"]:
        shifts = {i:long["gaps"][i]["shift_limits_mm"] for i in pair}
        i = max(pair,key=lambda k:shifts[k][0])
        j = min(pair,key=lambda k:shifts[k][1])
        lower,ls = loci(meshes[f"cable-{i+1}"],span,True)
        upper,us = loci(meshes[f"cable-{j}"],span,False)
        width = upper-(98.5-9*j)-(lower-(98.5-9*i))
        if abs(width-(shifts[j][1]-shifts[i][0]))>1e-9:
            raise ValueError("Surface witnesses disagree with full-span width")
        length,x,y = closest(ls,us)
        cases.append(dict(blades=pair,lower_cable=i+1,upper_cable=j,lower_max_z_mm=lower,upper_min_z_mm=upper,
                          lower_x_mm=ls,upper_x_mm=us,witness_x_mm=[x,y],length_mm=length,
                          limiting_width_mm=width,shift_deficit_mm=2.60-width))
    control = {}
    for key,file in (("source",DATA/"complex-workcell-001.glb"),("export",path)):
        digest = sha256(file.read_bytes()).hexdigest()
        if digest!=archive[key]["sha256"]:
            raise ValueError("Changed control")
        tracks = {m.metadata["name"]:m for m in trimesh.load_scene(file,process=False).dump()}
        extents = {}
        for i in (1,2,4,5):
            z = surface_vertices(tracks[f"cable-{i}"],[.50551,.51051])[:,2]*1000
            extents[i] = [float(z.min()),float(z.max())]
        control[key] = dict(sha256=digest,**summarize([dict(gaps=screen(extents,(1,4)))]))
    return dict(control=control,control_span_mm=[505.51,510.51],control_blades=[1,4],schema="daedalus.jacket_witness.v1",source_sha256=SOURCE,export_sha256=prior["sha256"],
                job=400,cases=cases,scope="Shortest interval containing both opposing full-span extrema "
                "for each pair. A weaker interference may occur over a shorter span.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
