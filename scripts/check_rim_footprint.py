"""Measure projected triangle coverage and first returns in five job 400 pixels."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_clearance import clip_xz
from scripts.measure_roller_visibility import first_hits
from scripts.measure_workcell_pin_depth_map import local_parts


def projected_fraction(triangle, center, pitch):
    local = np.array(triangle,dtype=float,copy=True)
    local[:,[0,2]] = (triangle[:,[0,2]]-center)/pitch
    poly = clip_xz(local, [(1,0,-.5),(-1,0,-.5),(0,1,-.5),(0,-1,-.5)])
    if len(poly) < 3:
        return 0.
    x,z = np.asarray(poly)[:,[0,2]].T
    return float(abs(x@np.roll(z,1)-z@np.roll(x,1))/2)


def pixel_change(source, decoded):
    """Pool each height map before subtraction and retain the paired-ray control."""
    if source.shape != decoded.shape or not source.size or not (
            np.isfinite(source).all() and np.isfinite(decoded).all()):
        raise ValueError("Expected complete matched footprints")
    change = {name:float((fn(decoded)-fn(source))*1000)
              for name,fn in (("mean",np.mean),("median",np.median),("nearest",np.max))}
    change["paired_median"] = float(np.median(decoded-source)*1000)
    return change


def study(root, data, aggregate=False):
    keys = ("rim-peaks","rim-depth","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    peaks,depth,manifest = map(json.loads,raw.values())
    if peaks["depth_sha256"]!=hashes["rim-depth"] or depth["inputs"]["diagonal"]!=hashes["diagonal"]:
        raise ValueError("Changed inputs")
    pitch = depth["pitch_um"]*1e-6
    scenes = {}
    for name,digest in manifest["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        scenes[name] = trimesh.load_scene(path,process=False)
    target, = [m for m in scenes["decoded.glb"].dump() if m.metadata["name"]==peaks["target"]]
    rows = []
    for ray in peaks["rows"]:
        center = np.array(ray["xz_m"])
        face = ray["hits"]["decoded.glb"][0]["face"]
        triangle = target.triangles[face]
        single = trimesh.Trimesh(triangle,[[0,1,2]],process=False)
        parts = {k:local_parts(s,center,pitch/2) for k,s in scenes.items()}
        samples = []
        for n in (32,64,128):
            grid = ((np.arange(n)+.5)/n-.5)*pitch
            x,z = np.meshgrid(center[0]+grid,center[1]+grid)
            def render(items):
                return first_hits(items,1,1,x,z)[0]
            source = render(parts["workcell.glb"])
            decoded = render(parts["decoded.glb"])
            wall = render([("wall",single)])
            valid = np.isfinite(source) & np.isfinite(decoded)
            visible = np.isfinite(wall) & np.isclose(wall,decoded,atol=1e-12,rtol=0)
            large = np.zeros_like(valid)
            large[valid] = decoded[valid]-source[valid] > .025
            samples.append(dict(n=n,paired=int(valid.sum()),visible=int(visible.sum()),
                                large=int(large.sum()),large_on_face=int((large & visible).sum())))
            if aggregate:
                samples[-1]["change_mm"] = pixel_change(source,decoded)
                samples[-1]["above_770_mm"] = [int((a>.770).sum()) for a in (source,decoded)]
        rows.append(dict(phase_um=ray["phase_um"],face=face,
                         projected_fraction=projected_fraction(triangle,center,pitch),samples=samples))
    return dict(inputs=hashes,pitch_um=depth["pitch_um"],rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--aggregate",action="store_true",help="Compare per-pixel height reductions")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),parser.parse_args().aggregate),
                     indent=2,allow_nan=False))
