"""Enclose continuous head rotations and find explicit projected cable contacts."""
import argparse
from hashlib import sha256
import json
from math import cos, sin, radians, isfinite
from pathlib import Path

from scripts.workcell_jacket_witness import DATA, ROOT, surface_vertices, trimesh

GRID_SHA = "3cae2eac43f34bafc9cadbbc10bb4a97fab968e01e3258e24a358b92cbe7bbac"
HALF = 1.75
OFFSET = 13.5
RADIUS = 2.544/2 + .002
X, Z = 508.01, 76.-.027


def padding(degrees):
    if not isfinite(degrees) or not 0 <= degrees <= 1:
        raise ValueError("Expected a rotation bound between zero and one degree")
    t = radians(degrees)
    # Componentwise displacement bounds for every corner about the shared pivot.
    a = HALF*(1-cos(t)) + (OFFSET+RADIUS)*sin(t)
    b = HALF*sin(t) + (OFFSET+RADIUS)*(1-cos(t))
    return a,b


def witness(x,z,offset,side,degrees):
    """Recover one allowed axial translation for an interior point near a blade end."""
    for angle in (-degrees,degrees):
        c,s = cos(radians(angle)),sin(radians(angle))
        for u in (-HALF+.00001,HALF-.00001):
            v = (z-Z-side*.010-u*s)/c
            dx = x-X-u*c+v*s
            if abs(dx) <= 1 and abs(v-offset-side*.002) < 1.272:
                return dict(rotation_deg=angle,axial_shift_mm=dx,lateral_error_mm=side*.010,
                            center_error_mm=side*.002,local_x_mm=u,local_z_mm=v,
                            surface_xz_mm=[x,z],blade_offset_mm=offset)


def screen(tracks,degrees):
    a,b = padding(degrees)
    span = [(X-1-HALF-a)/1000,(X+1+HALF+a)/1000]
    lower = float("inf")
    hits = []
    for i,offset,side in ((1,OFFSET,1),(2,OFFSET,-1),(4,-OFFSET,1),(5,-OFFSET,-1)):
        points = surface_vertices(tracks[f"cable-{i}"],span)*1000
        x,_,z = map(float,points[(side*points[:,2]).argmin()])
        gap = side*(z-Z-offset)-RADIUS-.010-b
        lower = min(lower,gap)
        if gap <= 0:
            hit = witness(x,z,offset,side,degrees)
            if hit:
                hits.append(dict(cable=i,**hit))
    status = "clear" if lower > 0 else "witnessed_overlap" if hits else "unresolved"
    return dict(bound_deg=degrees,status=status,lower_bound_mm=lower,hits=hits)


def study(candidate=None):
    raw = (DATA/"workcell-jacket-grid-v1.json").read_bytes()
    if sha256(raw).hexdigest() != GRID_SHA:
        raise ValueError("Grid archive changed")
    grid = json.loads(raw)
    prior = (DATA/"workcell-jacket-tolerance-v1.json").read_bytes()
    if sha256(prior).hexdigest() != grid["tolerance_sha256"]:
        raise ValueError("Tolerance archive changed")
    result = dict(schema="daedalus.jacket_angle.v1",grid_sha256=GRID_SHA,
                  scope="Full-height XZ projection. Shared pivot at (508.01,75.973) mm with +/-1 mm axial "
                        "and +/-10 um lateral translation. Independent +/-2 um local offsets and "
                        "+/-4 um full width errors. Negative enclosure margins alone are inconclusive.")
    paths = {"source": DATA/"complex-workcell-001.glb"}
    if candidate is None:
        paths["export"] = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb"
        result["job"] = 400
    else:
        paths["candidate"] = candidate
    for key,path in paths.items():
        digest = sha256(path.read_bytes()).hexdigest()
        if key != "candidate" and digest != json.loads(prior)[key]["sha256"]:
            raise ValueError("Changed mesh")
        tracks = {}
        for mesh in trimesh.load_scene(path,process=False).dump():
            name = mesh.metadata.get("name","")
            if name in ("cable-1","cable-2","cable-4","cable-5"):
                if name in tracks:
                    raise ValueError("Duplicate cable")
                tracks[name] = mesh
        if len(tracks) != 4:
            raise ValueError("Missing cable")
        rows = [screen(tracks,d) for d in (0,.01,.02,.025,.026,.03,.05,.1)]
        if key != "candidate":
            baseline = grid["cases"][0]["rows"][0]["side_margins_um"]["joint"][key]
            if abs(rows[0]["lower_bound_mm"]*1000-baseline) > 1e-8:
                raise ValueError("Zero rotation disagrees with grid")
        result[key] = dict(sha256=digest,rows=rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    print(json.dumps(study(parser.parse_args().candidate),indent=2,allow_nan=False))
