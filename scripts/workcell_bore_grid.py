"""Continuous pixel-origin error bounds and near-extreme depth witnesses."""
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_bore_fiducial as marker

PARENT = "4ca7a17ef10549751a4ac8f8b6c764722cc428af76bed48f2a12fe957577d056"


def envelope(edges,pitch,shift):
    lo,hi = edges
    if not np.isfinite([lo,hi,pitch,shift]).all() or pitch<=0 or hi-lo<pitch:
        raise ValueError("Expected at least one sample at every origin")
    cuts = np.unique([0.,lo%pitch,hi%pitch,pitch])
    corners = []
    second = 0.
    for a,b in zip(cuts[:-1],cuts[1:]):
        mid = (a+b)/2
        bias = pitch*(np.ceil((lo-mid)/pitch)+np.floor((hi-mid)/pitch))/2
        x,y = shift-bias-a,shift-bias-b
        second += (b-a)*(x*x+x*y+y*y)/(3*pitch)
        inset = min((b-a)/4,.001)
        corners.extend([(x,a+inset),(y,b-inset)])
    low,high = min(corners),max(corners)
    return dict(bounds_um=[low[0],high[0]],near_phases=[low[1]/pitch,high[1]/pitch],
                mean_square_um2=second,breaks_um=cuts.tolist())


def study(export):
    ref = marker.offset.phase.prior.pixels.archive("workcell-bore-fiducial-v1.json",PARENT)
    *geometry,shift,edges = marker.inputs(export)
    if edges.tolist()!=ref["observed_edges_um"] or shift.tolist()!=ref["shift_um"]:
        raise ValueError("Marker changed")
    cases = []
    for pitch in (10,25,50):
        axes = [envelope(e,pitch,s) for e,s in zip(edges.T,shift,strict=True)]
        witnesses = []
        for phase in marker.product(*(a["near_phases"] for a in axes)):
            residual = shift-marker.estimate(edges,pitch,phase)
            witnesses.append(dict(phase=phase,residual_um=residual.tolist(),
                                  adverse=marker.check(residual,*geometry)))
        bound = np.linalg.norm([max(map(abs,a["bounds_um"])) for a in axes])
        cases.append(dict(pitch_um=pitch,axes=axes,supremum_um=float(bound),
                          uniform_rms_um=float(np.sqrt(sum(a["mean_square_um2"] for a in axes))),
                          witnesses=witnesses))
    return dict(schema="daedalus.bore_grid.v1",parent_sha256=PARENT,cases=cases,
                scope="Ideal segmented rectangular footprint. Continuous origin limits and uniform RMS "
                "apply only to translation. Depth checked at four near-corner origins per pitch, "
                "inset by up to 0.001 um on each axis. No global depth bound.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
