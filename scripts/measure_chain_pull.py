"""First triangle contact during independent outward end pulls on the frozen chain."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from scripts.measure_slide_contact import first_contact
from scripts.prepare_interlocked_chain import shells


def swept_contact(moving, fixed, stroke):
    """Prune by swept bounding boxes, then solve continuous triangle contact."""
    low = moving.min(axis=1)+np.minimum(stroke,0)
    high = moving.max(axis=1)+np.maximum(stroke,0)
    lo,hi = fixed.min(axis=1),fixed.max(axis=1)
    tree = cKDTree((hi+lo)/2)
    radius = ((high-low).max(axis=1)+(hi-lo).max())/2+1e-9
    candidates = tree.query_ball_point((high+low)/2,radius,p=np.inf)
    best = None
    for i,indices in enumerate(candidates):
        for j in sorted(indices):
            if (hi[j]<low[i]-1e-9).any() or (lo[j]>high[i]+1e-9).any():
                continue
            hit = first_contact(moving[i:i+1],fixed[j:j+1],stroke)
            if hit and (best is None or hit["stroke_fraction"]<best["stroke_fraction"]):
                best = dict(stroke_fraction=hit["stroke_fraction"],moving_face=i,fixed_face=j,
                            travel_mm=hit["stroke_fraction"]*float(np.linalg.norm(stroke)),
                            point_mm=hit["point_mm"])
    return best


def measure(path,reference):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=reference["sha256"]:
        raise ValueError("Changed assembly")
    parts = shells(path)
    rows = []
    for i,j,direction in ((0,1,-1),(11,10,1)):
        stroke = np.array([direction*.5,0.,0.])
        # All other links start beyond the moving link and recede during the pull.
        for k,other in enumerate(parts):
            if k not in (i,j) and (direction*parts[i].vertices[:,0]).min()<=(direction*other.vertices[:,0]).max():
                raise ValueError("Unexpected overlap with another link")
        hit = swept_contact(parts[i].triangles*1000,parts[j].triangles*1000,stroke)
        gap = reference["rows"][min(i,j)]["gap_mm"]
        if hit is None or hit["travel_mm"]<gap-1e-6:
            raise ValueError("Expected a contact consistent with the static gap")
        rows.append(dict(moving=i,fixed=j,stroke_mm=stroke.tolist(),static_gap_mm=gap,**hit))
    return dict(sha256=digest,rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    data = Path("docs/physical_ai")
    ref = json.loads((data/"chain-web-613-clearance.json").read_text())
    report = dict(source=measure(data/"interlocked-chain-001.glb",ref["source"]))
    if args.export:
        report["export"] = measure(args.export,ref["export"])
    print(json.dumps(report,indent=2,allow_nan=False))
