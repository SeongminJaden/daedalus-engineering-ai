"""Test full-scene first returns against isolated bushings at the relocated stop."""
import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_field_travel import center
from scripts.check_height_budget import rank_floor
from scripts.check_hinge_scan import spot_average
from scripts.check_oblique_spots import pose_matrix
from scripts.check_paired_exposures import exposure_sites
from scripts.measure_roller_visibility import first_hits


def cast(triangles,rot,x,z):
    tri = triangles@rot
    uv = tri[:,:,[0,2]]
    keep = ((uv.min(axis=1)<=[x.max(),z.max()]) & (uv.max(axis=1)>=[x.min(),z.min()])).all(axis=1)
    depth,_ = first_hits([("surface",SimpleNamespace(triangles=tri[keep]))],1,1,x,z)
    if not np.isfinite(depth).all() or (depth>=0).any():
        raise ValueError("Invalid forward ray")
    return depth


def study(root,data,*,remaining=False):
    keys = ("height-recovery","yaw-readings","magnitudes","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    plan,yaw,archive,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(plan["inputs"][k]!=hashes[k] for k in keys[1:]):
        raise ValueError("Changed controls")
    choice, = plan["plans"]
    if choice["stop"]!=[0,-1000] or archive["step_um"]!=5 or archive["square"]["radius_um"]!=10:
        raise ValueError("Unexpected relocated grid")
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    views = [(choice["stop"],plan["results"])]
    if remaining:
        raw_budget = (data/"workcell-web-400-height-budget.json").read_bytes()
        hashes["height-budget"] = hashlib.sha256(raw_budget).hexdigest()
        if hashes["height-budget"]!=plan["inputs"]["height-budget"]:
            raise ValueError("Changed rank archive")
        budget = json.loads(raw_budget)
        if budget["stops"]!=plan["stops"] or choice["counts"][-1]==0:
            raise ValueError("Changed schedule")
        views = []
        for i,(stop,count) in enumerate(zip(plan["stops"],choice["counts"][:-1],strict=True)):
            if count:
                expected = {f:{name:[r["rank_floors_um"][i]] for name,r in parts.items()}
                            for f,parts in budget["results"].items()}
                views.append((stop,expected))
    reports = compare_views(root,views,pattern,archive,control,yaw)
    if remaining:
        return dict(inputs=hashes,views=reports)
    report, = reports
    return dict(inputs=hashes,site_ids=report["site_ids"],max_radius_um=report["max_radius_um"],results=report["results"])


def compare_views(root,views,pattern,archive,control,yaw):
    reports = [dict(stop=stop,results={}) for stop,_ in views]
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        scene = trimesh.load_scene(path,process=False).dump()
        full = np.concatenate([m.triangles for m in scene])*1e6
        lo,hi = full.min(axis=1),full.max(axis=1)
        for report,((angle,offset),reference) in zip(reports,views,strict=True):
            theta = np.deg2rad(angle)
            c,s = np.cos(theta),np.sin(theta)
            # Preserve the original integer-micrometre pivot in the 0° control.
            pivot = np.array(center(angle,offset))*1000 if angle else np.array([16005,offset])
            ids,local = exposure_sites(pattern@np.array([[c,s],[-s,c]]),pivot,archive["square"],roll=(angle+45)%90)
            grid = range(-50,51,5)
            x,z = (local+np.array([(i,j) for i in grid for j in grid])[:,None,:]).transpose(2,0,1)
            radial = float(np.hypot(x,z).max())
            report.update(site_ids=ids,max_radius_um=radial)
            results = report["results"]
            results[filename] = {}
            for name,(expected,) in reference[filename].items():
                tray,j = map(int,name.split("-")[1:])
                origin = np.array([(60+270*tray+(j%3-1)*70)*1000+pivot[0],787000+yaw["standoff_um"],
                                   (-620-(j//3-1)*70)*1000+pivot[1]])
                mesh, = [m for m in scene if m.metadata["name"]==name]
                part = mesh.triangles*1e6-origin
                # Every ray segment to its isolated hit lies inside this cube.
                near = full[((lo<=origin+6000)&(hi>=origin-6000)).all(axis=1)]-origin
                readings = []
                changed = 0
                maximum = far = 0.
                for row in yaw["results"][filename][name]:
                    roll = pose_matrix("y",-row["error_deg"])
                    for a,d in archive["results"][filename]["poses"]:
                        rot = pose_matrix(a,d)@roll
                        isolated = cast(part,rot,x,z)
                        far = max(far,float(-isolated.min()))
                        if np.hypot(radial,far)>=6000:
                            raise ValueError("Ray exceeds scene selection")
                        depth = cast(near,rot,x,z)
                        delta = np.abs(depth-isolated)
                        changed += int((delta>1e-6).sum())
                        maximum = max(maximum,float(delta.max()))
                        y = (np.stack([x,depth,z],axis=-1)@rot.T)[:,:,1]
                        readings.append(abs(spot_average(y.reshape(21,21,-1),8)+yaw["standoff_um"]))
                ranks = rank_floor(np.asarray(readings))
                results[filename][name] = dict(rays=len(readings)*x.size,changed=changed,max_delta_um=maximum,
                    far_um=far,rank_delta_um=float(np.max(abs(ranks-expected))),floor_um=ranks.tolist())
    return reports


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remaining",action="store_true",help="Check the other five active stops")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),remaining=parser.parse_args().remaining),
                     indent=2,allow_nan=False))
