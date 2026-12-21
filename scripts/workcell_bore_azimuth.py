"""Separate spatial coverage from finite sampling for the WEB 400 pin sweep."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_bore_intercepts as prior
from scripts.measure_bin_rim_sweep import clip
from scripts.measure_workcell_depth import face_clearance

PARENT = "c8e390f6d53d2bf9f8f1eda07358d6a159349f7629e6564f5731a805ae8e92d3"


def crop(triangles, origin):
    pieces = []
    for tri in triangles:
        poly = tri
        for axis,low,high in ((0,8.1,16.1),(2,-6.,4.)):
            poly = clip(poly,axis,origin[axis]+low/1000,1)
            poly = clip(poly,axis,origin[axis]+high/1000,-1)
        for i in range(1,len(poly)-1):
            pieces.append(poly[[0,i,i+1]])
    return np.asarray(pieces)


def contact(triangles,axis,radius,top,bottom):
    bracket = prior.entry_bracket(triangles,axis,radius_mm=radius,top=top+.003,
                                  bottom=bottom-.003,tolerance=1e-9)
    if bracket is None:
        raise ValueError("Expected a contact witness")
    lo,hi = [d-3 for d in bracket]
    witness = face_clearance(triangles,axis,top-hi/1000,top+.003)
    if witness["radius_mm"]>radius+1e-9:
        raise ValueError("Invalid contact bracket")
    position = np.array(witness["witness_xyz_m"])
    x,z = position[[0,2]]-axis
    return dict(depth_mm=[lo,hi],xyz_mm=(position*1000).tolist(),
                azimuth_deg=float(np.degrees(np.arctan2(z,x))),radius_mm=witness["radius_mm"])


def study(export):
    record = prior.pixels.archive("workcell-bore-intercepts-v1.json",PARENT)
    pin = prior.pixels.archive("workcell-pin-visibility-400.json",record["pin_sha256"])
    raw = export.read_bytes()
    src = (prior.pixels.labels.ROOT/"complex-workcell-001.glb").read_bytes()
    if sha256(raw).hexdigest()!=pin["candidate_sha256"] or sha256(src).hexdigest()!=pin["source_sha256"]:
        raise ValueError("Unexpected scene")
    mesh, = [m for m in prior.pixels.labels.load(raw).dump() if prior.bushing_name(m)==prior.SITE]
    origin, = [np.array([x-.014,0.,z]) for name,x,z in prior.pixels.labels.sites() if name==prior.SITE]
    box = prior.bounds(prior.pixels.labels.load(src),prior.SITE)
    args = (np.array(record["source_axis_xz_mm"])/1000,record["radius_mm"],box[1,1],box[0,1])
    full = contact(mesh.triangles,*args)
    local = contact(crop(mesh.triangles,origin),*args)
    a,b = full["depth_mm"]
    c,d = local["depth_mm"]
    sample = record["intercepts"]["first_inside_pin"]["depth_mm"]
    if a>record["first_contact_mm"][1] or b<record["first_contact_mm"][0] or c>sample or d<a:
        raise ValueError("Inconsistent contact order")
    return dict(schema="daedalus.bore_azimuth.v1",parent_sha256=PARENT,full=full,local=local,
                coverage_delay_mm=[max(0.,c-b),d-a],sampling_delay_mm=[max(0.,sample-d),sample-c],
                scope="Bushing 3-2. Same axis, source lip and 19.96 mm pin. Local continuous "
                "sweep clipped to the optical rectangle. Azimuth from +X toward +Z. Witnesses "
                "at contacting bracket endpoints need not be unique.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
