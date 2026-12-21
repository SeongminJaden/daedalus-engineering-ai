"""Offset the optical rim without changing the physical pin axis or entry depth."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_bore_phase as phase

PARENT = "4a134eef299735eef42f3b5d54179365bb98bf2e49fdcd02ed7840221aec8e6c"
SITE = "bushing-3-5"
COUNT = 512


def complement(intervals,period):
    cursor = 0.
    result = []
    for a,b in intervals:
        if a>cursor:
            result.append((cursor,a))
        cursor = b
    if cursor<period:
        result.append((cursor,period))
    return result


def assess(mesh,axis,radius,top,bracket,limit):
    period = phase.TAU/COUNT
    lo,hi = bracket
    result = {}
    for direction,threshold in (("early",lo-limit),("late",hi+limit)):
        arcs = phase.rim_arcs(mesh,axis,radius,top-threshold/1000)
        missing = phase.gaps(arcs,COUNT)
        # Early requires at least one shallow hit, late requires none by the cutoff.
        adverse = complement(missing,period) if direction=="early" else missing
        row = dict(phase_fraction=sum(b-a for a,b in adverse)/period)
        if adverse:
            left,right = max(adverse,key=lambda pair:pair[1]-pair[0])
            angle = (left+right)/2
            theta = angle+np.arange(COUNT)*period
            xz = axis+radius*np.column_stack((np.cos(theta),np.sin(theta)))
            y,_ = phase.first_hits([(SITE,mesh)],1,1,*xz.T)
            depth = float((top-y.max())*1000)
            err = lo-depth if direction=="early" else depth-hi
            if not np.isfinite(err) or err<=limit:
                raise ValueError("Unconfirmed phase witness")
            row.update(phase_deg=float(np.degrees(angle)),depth_mm=depth,error_lower_mm=err)
        result[direction] = row
    return result


def study(export):
    prior = phase.prior
    parent = prior.pixels.archive("workcell-bore-phase-v1.json",PARENT)
    sampling = prior.pixels.archive("workcell-bore-sampling-v1.json",parent["parent_sha256"])
    pin = prior.pixels.archive("workcell-pin-visibility-400.json",sampling["pin_sha256"])
    raw = export.read_bytes()
    src = (prior.pixels.labels.ROOT/"complex-workcell-001.glb").read_bytes()
    if sha256(raw).hexdigest()!=pin["candidate_sha256"] or sha256(src).hexdigest()!=pin["source_sha256"]:
        raise ValueError("Wrong workcell")
    mesh, = [m for m in prior.pixels.labels.load(raw).dump() if prior.bushing_name(m)==SITE]
    box = prior.bounds(prior.pixels.labels.load(src),SITE)
    center = box.mean(axis=0)[[0,2]]
    bracket = sampling["cases"][SITE]["contact"]["depth_mm"]
    rows = []
    for distance in (0,10,25,50,100):
        for deg in range(0,360 if distance else 1,45):
            theta = np.radians(deg)
            axis = center+distance*1e-6*np.array([np.cos(theta),np.sin(theta)])
            rows.append(dict(offset_um=distance,heading_deg=deg,
                             **assess(mesh,axis,pin["pin_diameter_mm"]/2000,box[1,1],
                                      bracket,sampling["target_mm"])))
    return dict(schema="daedalus.bore_offset.v1",parent_sha256=PARENT,site=SITE,
                rays=COUNT,contact_mm=bracket,cases=rows,
                scope="Optical XZ offsets from +X toward +Z. Physical pin fixed. Phase fractions "
                "use opposite outer limits of the contact bracket for 50 micrometer errors. "
                "Only sampled offsets are tested. Each adverse interval set has one direct witness.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
