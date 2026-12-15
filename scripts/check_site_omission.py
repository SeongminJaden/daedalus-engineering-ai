"""Effect of removing site 5 only at the penultimate view of job 400."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_oblique_spots import measure,pose_matrix
from scripts.check_paired_exposures import exposure_sites


def retained(minima,stops,counts):
    """Discard the two strongest directions before allowing three dropouts."""
    totals = {}
    for hits,(angle,_),n in zip(minima,stops,counts,strict=True):
        totals[angle] = totals.get(angle,0)+hits*n
    return sum(sorted(totals.values())[:-2])


def study(root,data):
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes()
           for k in ("paired-exposures","diagonal","magnitudes","three-dropouts","tilt")}
    pair,control,archive,plan,tilt = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (any(pair["inputs"][k]!=hashes[k] for k in ("diagonal","magnitudes"))
            or plan["control_sha256"]!=hashes["magnitudes"] or tilt["sha256"]!=control["sha256"]):
        raise ValueError("Changed controls")
    high = 250+next(c["common_sufficient_lift_um"] for c in tilt["cases"] if c["tilt_deg"]==2)
    pattern = (mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985])@np.array([[0,1],[-1,0]])
    pivot = np.array([-250,16005])
    ids,sites = exposure_sites(pattern,pivot,archive["square"])
    keep = np.array(ids)!=5
    index = plan["stops"].index([90,250])
    threshold = 1000*(control["height_gate_mm"]+control["depth_bound_mm"])
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        meshes = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
        prior = archive["results"][filename]
        if prior["stops"]!=plan["stops"]:
            raise ValueError("Changed stop order")
        def readings(name,poses):
            tray,j = map(int,name.split("-")[1:])
            x = (60+270*tray+(j%3-1)*70)*1000+pivot[0]
            z = (-620-(j//3-1)*70)*1000+pivot[1]
            tri = meshes[name].triangles*1e6-[x,787000,z]
            measurements = []
            for axis,angle,height in poses:
                _,y,_ = measure(tri-[0,height,0],sites,pose_matrix(axis,angle),archive["step_um"],
                                registration=True,radius=archive["square"]["radius_um"])
                measurements.append(np.abs(y+height))
            return np.vstack(measurements)

        view = pair["results"][filename]
        angles = [c["tilt_deg"] for c in view["views"][0]["cases"]]
        local = readings(pair["target"],[(axis,angle,view["standoff_um"]+shift) for angle in angles
                         for axis in (range(0,360,45) if angle else [0]) for shift in (-50,0,50)])
        rows = []
        for name,values in prior["minima"].items():
            absolute = readings(name,[(a,d,high) for a,d in prior["poses"]])
            hits = absolute>threshold
            before = int(hits.sum(axis=1).min())
            after = int(hits[:,keep].sum(axis=1).min())
            if before!=values[index]:
                raise ValueError("Archived stop count changed")
            changed = list(values)
            changed[index] = after
            scores = [retained(v,plan["stops"],plan["capped_counts"]) for v in (values,changed)]
            rows.append(dict(name=name,stop_minima=[before,after],retained=scores,
                             site_hits=int(hits[:,~keep].sum())))
        results[filename] = dict(local_combinations=len(local),local_site_hits=int((local[:,~keep]>threshold).sum()),
                                 local_peak_abs_um=float(local[:,~keep].max()),rows=rows,
                                 confirmed=[[r["name"] for r in rows if r["retained"][i]>3] for i in (0,1)])
    return dict(inputs=hashes,threshold_um=threshold,archive_standoff_um=high,site_ids=ids,results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
