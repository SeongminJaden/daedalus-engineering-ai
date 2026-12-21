"""Shared X placement for a finite deck reference under bounded XZ translation."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_pin_aperture as aperture

gap = aperture.gap
PARENT = "c9b3a02ae03bb16a2a762b838cc62e431943a15a319f8c877e0911f04ac974d4"


def solve(left,right,shift_mm,width_mm):
    if not (left<0<right and shift_mm>=0 and width_mm>0):
        raise ValueError("Expected an open gap and positive footprint")
    reach = shift_mm+width_mm/2
    x = (left+right)/2
    margin = (right-left)/2-reach
    return dict(width_mm=width_mm,center_shift_mm=x,margin_mm=margin,
                nominal_margin_mm=min(-left,right)-reach,
                open_interval_mm=[left+reach,right-reach] if margin>0 else None)


def study(directory):
    root = gap.fault.tilt.prior.ROOT
    raw = (root/"workcell-pin-aperture-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=PARENT:
        raise ValueError("Changed aperture inputs")
    old = (root/"workcell-pin-gap-v1.json").read_bytes()
    if sha256(old).hexdigest()!=json.loads(raw)["parent_sha256"]:
        raise ValueError("Changed gap inputs")
    edges = json.loads(old)
    # Nested Z strips have monotone extrema. Equal endpoint values fix every intermediate value.
    bounds = {}
    for asset in ("source","export"):
        narrow,wide = edges[asset]
        if [narrow["z_half_span_mm"],wide["z_half_span_mm"]]!=[3.5,5.]:
            raise ValueError("Changed Z strip")
        x = [[s["edge_offset_mm"][0] for s in r["sides"]] for r in (narrow,wide)]
        if x[0]!=x[1]:
            raise ValueError("Nonconstant limiting edge")
        bounds[asset] = x[0]
    left = max(v[0] for v in bounds.values())
    right = min(v[1] for v in bounds.values())
    cases = [solve(left,right,3.5,w) for w in (2.,2.95,2.96,3.)]
    label = json.loads((root/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    for asset,file in (("source","workcell.glb"),("export","workcell_glb.low.glb")):
        _,rollers,_ = gap.window(directory/file,label[asset+"_sha256"])
        for row in cases:
            # The union of all translated squares is one enlarged square.
            size = (row["width_mm"]+7.)/1000
            center = gap.CENTER+[row["center_shift_mm"]/1000,0.]
            row[asset+"_margin_mm"] = 1000*min(aperture.crossing(m,center,size) for _,m in rollers)
    for row in cases:
        if abs(min(row["source_margin_mm"],row["export_margin_mm"])-row["margin_mm"])>1e-9:
            raise ValueError("Direct strip check disagrees")
    return dict(schema="daedalus.pin_centering.v1",parent_sha256=PARENT,bounds_mm=bounds,
                common_gap_mm=[left,right],width_supremum_mm=right-left-7,cases=cases,
                scope="One X adjustment in the original connected roller gap. Fixed nominal Z. "
                "Independent X and Z translations up to 3.5 mm. Axis-aligned squares up to 3 mm. "
                "Strict separation from both meshes. No manufacturing or camera calibration uncertainty.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
