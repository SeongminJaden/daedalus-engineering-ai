"""Inspect WEB 400 pitch at mesh vertices and projected edge crossings near X=345 mm."""
from hashlib import sha256
from itertools import combinations
import json

from scripts.workcell_jacket_pitch import ROOT, DATA, np, trimesh, sections

SOURCE = "9d57b4bffd2484cc5335c52cf4ca5d7f8f24063b57cb52f7a46b591ceb645ab7"
LEFT, RIGHT = 340.,350.


def crossings(edges):
    lines = []
    for (x,z),(u,w) in edges:
        if x==u or min(x,u)>RIGHT or max(x,u)<LEFT:
            continue
        slope = (w-z)/(u-x)
        lines.append((min(x,u),max(x,u),slope,z-slope*x))
    for (a,b,m,p),(c,d,n,q) in combinations(lines,2):
        if m!=n:
            x = (q-p)/(m-n)
            if max(a,c,LEFT)+1e-9<x<min(b,d,RIGHT)-1e-9:
                yield float(x)


def inspect(path,digest):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Unexpected mesh")
    vertices,cross = set(),set()
    for mesh in trimesh.load_scene(path,process=False).dump():
        if mesh.metadata.get("name","").startswith("cable-"):
            points = np.asarray(mesh.vertices)[:,[0,2]]*1000
            vertices.update(float(x) for x in points[:,0] if LEFT<x<RIGHT)
            cross.update(crossings(points[mesh.edges_unique]))
    grid = {340.,342.5,345.,347.5,350.}
    report = sections(path,digest,sorted(grid|vertices|cross))
    def peak(stations):
        row = max((r for r in report["sections"] if r["x_mm"] in stations),
                  key=lambda r:max(r["residual_mm"]))
        return dict(x_mm=row["x_mm"],first_cable=int(np.argmax(row["residual_mm"])),
                    residual_mm=max(row["residual_mm"]),centers_mm=row["centers_mm"])
    return dict(sha256=digest,vertex_planes=len(vertices),crossing_planes=len(cross),
                total_planes=len(report["sections"]),grid=peak(grid),with_vertices=peak(grid|vertices),
                with_crossings=peak(grid|vertices|cross))


def study():
    raw = (DATA/"workcell-jacket-pitch-split-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Pitch calibration changed")
    archive = json.loads(raw)
    files = ROOT/"artifacts/beta/complex-workcell-001"
    return dict(schema="daedalus.jacket_pitch_peak.v1",source_sha256=SOURCE,job=400,
                source=inspect(DATA/"complex-workcell-001.glb",archive["source"]["sha256"]),
                export=inspect(files/"workcell_glb.low.glb",archive["export"]["sha256"]),
                scope="Local projected midpoint samples at X=340 to 350 mm, including internal edge "
                      "crossings within each jacket. No whole-run or continuous bound.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
