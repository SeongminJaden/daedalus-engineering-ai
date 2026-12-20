"""Bracket the first interfering axial span at a fixed two-blade center."""
from hashlib import sha256
import json

from scripts.workcell_jacket_placement_band import ROOT, DATA, LENGTH, capacity

SOURCE = "ca67dd5596ff62d9b2be80d7271b5b27b07417a262d9698d3ee332addcbeeff5"
CENTER = 508.01
WIDTHS = (2.56,2.57,2.58,2.59,2.60,2.61,2.62,2.65)


def bracket(limit,width):
    def at(length):
        return limit(CENTER-length/2,CENTER+length/2)
    # Enlarging a centered span can only remove feasible translations.
    lo,hi = 0.,LENGTH
    if at(lo)<width:
        return dict(width_mm=width,status="interference_at_center_plane")
    if at(hi)>=width:
        return dict(width_mm=width,status="fits_through_5_mm")
    for _ in range(16):
        mid = (lo+hi)/2
        if at(mid)>=width:
            lo = mid
        else:
            hi = mid
    return dict(width_mm=width,status="bracketed",fits_mm=lo,interferes_mm=hi,
                capacity_at_fit_mm=at(lo),capacity_at_interference_mm=at(hi))


def study():
    raw = (DATA/"workcell-jacket-placement-band-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Placement archive changed")
    prior = json.loads(raw)
    result = dict(schema="daedalus.jacket_crop.v1",source_sha256=SOURCE,job=400,center_mm=CENTER,
                  scope="Blades 1 and 4 with shared translation. Tangency counts as a fit. "
                        "Nested clips of the original meshes at a fixed center, not reoptimized crops.")
    for key,path in (("source",DATA/"complex-workcell-001.glb"),
                     ("export",ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb")):
        limit = capacity(path,prior[key])
        full = limit(CENTER-LENGTH/2,CENTER+LENGTH/2)
        if abs(full-prior[key]["samples"][2]["width_mm"])>1e-9:
            raise ValueError("Five-millimetre control differs")
        result[key] = dict(sha256=prior[key]["sha256"],center_capacity_mm=limit(CENTER,CENTER),
                           full_capacity_mm=full,rows=[bracket(limit,w) for w in WIDTHS])
    return result


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
