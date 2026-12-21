"""Continuous rotation coverage of uniform pin-rim layouts on WEB 400."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts.measure_bin_rim_sweep import clip
from scripts.workcell_bore_sampling import first_hits, prior

PARENT = "f20c89917c6031d1afd76d6770730ac09b8f2a31464a5d3a15e2b1113034e225"
TAU = 2*np.pi


def arcs(poly):
    """Intersect a convex polygon in radius-normalized XZ with the unit circle."""
    edges = np.roll(poly,-1,axis=0)-poly
    normals = np.column_stack((-edges[:,1],edges[:,0]))
    offsets = (normals*poly).sum(axis=1)
    if abs(offsets.sum())<1e-14:
        return []
    if offsets.sum()>0:
        normals,offsets = -normals,-offsets
    lengths = np.linalg.norm(normals,axis=1)
    valid = lengths>1e-14
    n = normals[valid]/lengths[valid,None]
    h = offsets[valid]/lengths[valid]
    if np.any(h>=1):
        return []
    phi = np.arctan2(n[:,1],n[:,0])
    span = np.arccos(np.clip(h,-1,1))
    cuts = np.unique(np.r_[0.,(phi-span)%TAU,(phi+span)%TAU,TAU])
    mid = (cuts[1:]+cuts[:-1])/2
    inside = (n@np.array([np.cos(mid),np.sin(mid)])>=h[:,None]).all(axis=0)
    return [(float(a),float(b)) for a,b in zip(cuts[:-1][inside],cuts[1:][inside])]


def gaps(intervals,count):
    period = TAU/count
    parts = []
    for a,b in intervals:
        if b-a>=period:
            return []
        start = a%period
        end = start+(b-a)
        parts.append((start,min(period,end)))
        if end>period:
            parts.append((0.,end-period))
    cursor = 0.
    missing = []
    for start,end in sorted(parts):
        if start>cursor+1e-12:
            missing.append((cursor,start))
        cursor = max(cursor,end)
    if period>cursor+1e-12:
        missing.append((cursor,period))
    return missing


def rim_arcs(mesh,axis,radius,floor):
    intervals = []
    for tri in mesh.triangles[mesh.triangles[:,:,1].max(axis=1)>=floor]:
        poly = clip(tri,1,floor,1)
        if len(poly)>=3:
            intervals.extend(arcs((poly[:,[0,2]]-axis)/radius))
    return intervals


def study(export):
    archive = prior.pixels.archive("workcell-bore-sampling-v1.json",PARENT)
    pin = prior.pixels.archive("workcell-pin-visibility-400.json",archive["pin_sha256"])
    raw = export.read_bytes()
    src = (prior.pixels.labels.ROOT/"complex-workcell-001.glb").read_bytes()
    if sha256(raw).hexdigest()!=pin["candidate_sha256"] or sha256(src).hexdigest()!=pin["source_sha256"]:
        raise ValueError("Changed scene")
    source = prior.pixels.labels.load(src)
    radius = pin["pin_diameter_mm"]/2000
    cases = {}
    for mesh in prior.pixels.labels.load(raw).dump():
        name = prior.bushing_name(mesh)
        if name not in archive["cases"]:
            continue
        box = prior.bounds(source,name)
        axis = box.mean(axis=0)[[0,2]]
        lo,hi = archive["cases"][name]["contact"]["depth_mm"]
        floor = box[1,1]-(lo+archive["target_mm"])/1000
        intervals = rim_arcs(mesh,axis,radius,floor)
        layouts = {}
        for count in (128,256,512):
            missing = gaps(intervals,count)
            row = dict(covered=not missing,uncovered_fraction=sum(b-a for a,b in missing)*count/TAU)
            if missing:
                a,b = max(missing,key=lambda r:r[1]-r[0])
                phase = (a+b)/2
                theta = phase+np.arange(count)*TAU/count
                xz = axis+radius*np.column_stack((np.cos(theta),np.sin(theta)))
                y,_ = first_hits([(name,mesh)],1,1,*xz.T)
                error = float((box[1,1]-y.max())*1000-hi)
                if not np.isfinite(error) or error<=archive["target_mm"]:
                    raise ValueError("Unconfirmed phase gap")
                row.update(failing_phase_deg=float(np.degrees(phase)),error_lower_mm=error)
            layouts[str(count)] = row
        cases[name] = layouts
    if set(cases)!=set(archive["cases"]):
        raise ValueError("Changed placements")
    return dict(schema="daedalus.bore_phase.v1",parent_sha256=PARENT,cases=cases,
                scope="Continuous phase with a 1e-12 rad interval merge tolerance. Clip at the "
                "clear bracket end plus 50 micrometers. Test the widest uncovered interval "
                "midpoint against the opposite bracket end. Isolated surface geometry only.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False,sort_keys=True))
