"""Screen three separator blades against actual projected jacket surfaces at the pitch peak."""
from hashlib import sha256
import json

from scripts.workcell_jacket_pitch import ROOT, DATA, trimesh

SOURCE = "6f00e479ed2ab522854eeba9a2a83b51307fb59ce67e059cac53c8d4fc23686b"
PAIRS = (3,4,6)


def screen(extents,indices=PAIRS):
    result = []
    for i in indices:
        center = 98.5-9*i
        lower = extents[i+1][1]
        upper = extents[i][0]
        result.append(dict(first_cable=i,center_mm=center,lower_mm=lower,upper_mm=upper,
                           gap_mm=upper-lower,shift_limits_mm=[lower-center,upper-center]))
    return result


def summarize(rows):
    lo = max(g["shift_limits_mm"][0] for r in rows for g in r["gaps"])
    hi = min(g["shift_limits_mm"][1] for r in rows for g in r["gaps"])
    independent = []
    for group in zip(*(row["gaps"] for row in rows),strict=True):
        a = max(g["shift_limits_mm"][0] for g in group)
        b = min(g["shift_limits_mm"][1] for g in group)
        independent.append(dict(first_cable=group[0]["first_cable"],shift_mm=(a+b)/2,max_width_mm=b-a))
    return dict(independent=independent,fixed_max_width_mm=2*min(-lo,hi),translated_max_width_mm=hi-lo,
                best_shift_mm=(hi+lo)/2,minimum_gap_mm=min(g["gap_mm"] for r in rows for g in r["gaps"]),
                widths=[dict(width_mm=w,fixed_clearance_mm=min(-lo,hi)-w/2,
                             translated_clearance_mm=(hi-lo-w)/2) for w in (2.60,2.90)])


def inspect(path,control):
    if sha256(path.read_bytes()).hexdigest()!=control["sha256"]:
        raise ValueError("Unexpected mesh")
    tracks = {}
    for mesh in trimesh.load_scene(path,process=False).dump():
        key = mesh.metadata.get("name","")
        if key.startswith("cable-"):
            if key in tracks:
                raise ValueError("Duplicate jacket")
            tracks[key] = mesh
    rows = []
    for c in control["sections"]:
        extents = {}
        for i in range(3,8):
            segments = trimesh.intersections.mesh_plane(tracks[f"cable-{i}"],[1,0,0],[c["x_mm"]/1000,0,0])
            z = segments[:,:,2]*1000
            extents[i] = [float(z.min()),float(z.max())]
            if i in (4,7) and abs(sum(extents[i])/2-c[f"cable_{i}"]["midpoint_z_mm"])>1e-7:
                raise ValueError("Section changed")
        rows.append(dict(x_mm=c["x_mm"],gaps=screen(extents)))
    return dict(sha256=control["sha256"],sections=rows,**summarize(rows))


def study():
    raw = (DATA/"workcell-jacket-centroid-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Changed centroid archive")
    prior = json.loads(raw)
    files = ROOT/"artifacts/beta/complex-workcell-001"
    return dict(schema="daedalus.jacket_blades.v1",job=400,source_sha256=SOURCE,
                source=inspect(DATA/"complex-workcell-001.glb",prior["source"]),
                export=inspect(files/"workcell_glb.low.glb",prior["export"]),
                scope="Three full-height blades on the nominal pitch grid. One shared Z translation "
                      "across three sampled planes. Signed clearances per side, tangency at zero.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
