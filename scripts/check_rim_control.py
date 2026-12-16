"""Audit median height differences missed by the job 400 crossing criterion."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits
from scripts.measure_workcell_pin_depth_map import local_parts


def study(root, data):
    keys = ("sites","mirror","east","west")
    raw = {k:(data/f"workcell-web-400-rim-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    reports = {k:json.loads(v) for k,v in raw.items()}
    ref = reports["sites"]
    for report in reports.values():
        if any(report[k]!=ref[k] for k in ("inputs","reference","pitch_um","threshold_mm","n")):
            raise ValueError("Inconsistent strip inputs")
    rows = []
    for group in zip(*(r["rows"] for r in reports.values()),strict=True):
        site = group[0]["site"]
        center = group[0]["source_center_xz_m"]
        if any(r["site"]!=site or r["source_center_xz_m"]!=center for r in group):
            raise ValueError("Site registration changed")
        if site==ref["reference"]:
            continue
        a,b = [np.array([r["median_mm"][k] for r in group]) for k in ("workcell.glb","decoded.glb")]
        if not np.all(a>ref["threshold_mm"]) or not np.isfinite(b).all():
            raise ValueError("Expected upper source returns and complete decoded footprints")
        i,j = np.unravel_index((a-b).argmax(),a.shape)
        rows.append(dict(site=site,strip=keys[i],index=int(j),drop_mm=float(a[i,j]-b[i,j]),
                         minimum_margin_mm=float(b.min()-ref["threshold_mm"]),
                         crossings=int((b<=ref["threshold_mm"]).sum())))
    control, = [r for r in rows if not r["crossings"]]
    strip = reports[control["strip"]]
    record, = [r for r in strip["rows"] if r["site"]==control["site"]]
    index = control["index"]
    center = (np.array(record["source_center_xz_m"])+strip["anchor_xz_m"]
              +np.array(strip["offsets_um"][index])*1e-6)
    pitch = ref["pitch_um"]*1e-6
    manifest = (data/"workcell-web-400-diagonal.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest()!=ref["inputs"]["diagonal"]:
        raise ValueError("Changed mesh manifest")
    samples = {}
    for name,digest in json.loads(manifest)["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        parts = local_parts(trimesh.load_scene(path,process=False),center,pitch/2)
        samples[name] = []
        for n in (32,64,128,256,512):
            grid = ((np.arange(n)+.5)/n-.5)*pitch
            x,z = np.meshgrid(center[0]+grid,center[1]+grid)
            y,owner = first_hits(parts,1,1,x,z)
            if not np.all(owner==control["site"]):
                raise ValueError("Unexpected owner")
            y *= 1000
            mid = y.size//2
            pair = np.partition(y.ravel(),[mid-1,mid])[mid-1:mid+1]
            if n==ref["n"] and abs(pair.mean()-record["median_mm"][name][index])>1e-6:
                raise ValueError("Median replay changed")
            samples[name].append(dict(n=n,middle_mm=pair.tolist(),above=int((y>ref["threshold_mm"]).sum())))
    return dict(inputs=hashes,threshold_mm=ref["threshold_mm"],rows=rows,control_xz_m=center.tolist(),samples=samples)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
