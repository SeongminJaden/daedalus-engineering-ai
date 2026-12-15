"""Separate physical ray displacement from height reference error at bushing-2-5."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_field_travel import center
from scripts.check_oblique_spots import measure,pose_matrix
from scripts.check_paired_exposures import exposure_sites


def score(values,ids,poses,shifts,gate):
    """Smallest second-largest absolute departure across pose and offset."""
    absolute = np.abs(values)
    second = np.argsort(absolute,axis=-1)[:,:,-2]
    level = np.take_along_axis(absolute,second[:,:,None],axis=-1)[:,:,0]
    i,j = np.unravel_index(level.argmin(),level.shape)
    return dict(min_hits=int((absolute>gate).sum(axis=-1).min()),
                second_um=round(float(level[i,j]),6),site=ids[second[i,j]],
                pose_deg=poses[i],offset_um=shifts[j])


def study(root,data):
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes()
           for k in ("yaw-readings","magnitudes","diagonal")}
    prior,archive,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(prior["inputs"][k]!=hashes[k] for k in ("magnitudes","diagonal")):
        raise ValueError("Changed calibration")
    target = "bushing-2-5"
    stop = [180,-750]
    index = prior["stops"].index(stop)
    pivot = np.array(center(*stop))*1000
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    square = archive["square"]
    ids,local = exposure_sites(-pattern,pivot,square)
    radius = square["radius_um"]
    grid = range(-radius,radius+1,5)
    shifts = (np.array([(a,b) for a in grid for b in grid])+square["center_um"]).tolist()
    gate = 1000*(control["height_gate_mm"]+control["depth_bound_mm"])
    results = {}
    witness = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        scene = trimesh.load_scene(path,process=False).dump()
        mesh, = [m for m in scene if m.metadata["name"]==target]
        origin = np.array([670000+pivot[0],787000,-620000+pivot[1]])
        tri = mesh.triangles*1e6-origin
        # Check the zero-yaw loss with the same five spots against the entire scene.
        full = np.concatenate([m.triangles for m in scene])*1e6-origin
        spots = local+[35,-30]-np.array(square["center_um"])
        def read(surface):
            return measure(surface-[0,980,0],spots,pose_matrix(180,2),archive["step_um"])[1]+980
        absolute = read(full)
        if not np.allclose(absolute,read(tri),rtol=0,atol=1e-6):
            raise ValueError("Scene occlusion changed the witness")
        witness[filename] = absolute.round(6).tolist()
        poses = archive["results"][filename]["poses"]
        rows = []
        for old in prior["results"][filename][target]:
            yaw = old["error_deg"]
            roll = pose_matrix("y",-yaw)
            for shift in (-50,0,50):
                height = prior["standoff_um"]+shift
                values = np.array([measure(tri-[0,height,0],local,pose_matrix(a,d)@roll,
                    archive["step_um"],registration=True,radius=radius)[1] for a,d in poses])
                known = score(values+height,ids,poses,shifts,gate)
                if shift==0 and known["min_hits"]!=old["minima"][index]:
                    raise ValueError("Nominal reading changed")
                rows.append(dict(yaw_deg=yaw,shift_um=shift,known=known,
                    nominal=score(values+prior["standoff_um"],ids,poses,shifts,gate)))
        results[filename] = rows
    return dict(inputs=hashes,target=target,stop=stop,site_ids=ids,gate_um=gate,full_scene_um=witness,results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
