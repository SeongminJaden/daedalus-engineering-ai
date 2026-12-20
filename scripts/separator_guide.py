"""Compare independent centering, a fixed guide and one shared Z adjustment."""
from hashlib import sha256
import json

import numpy as np

from scripts.separator_slot import DATA, DENSE_M, NAMES, SOURCE, OPENINGS_MM, landmarks
from scripts.separator_sampling import control


def study(blob):
    source = (DATA/"jacket-separator-001.glb").read_bytes()
    if sha256(source).hexdigest() != SOURCE:
        raise ValueError("Changed frame reference")

    def sections(data,widths):
        rows = landmarks(data,DENSE_M,widths=widths)
        return np.array([rows[k][3::2] for k in NAMES])

    dz = sections(blob,False)-sections(source,False)
    width = sections(blob,True)
    bottom,top = dz-width/2,dz+width/2
    lo,hi = float(bottom.min()),float(top.max())
    adjustment = (hi+lo)/2

    def witness(index):
        i,j = np.unravel_index(index,width.shape)
        return dict(cable=NAMES[i],x_m=DENSE_M[j],shift_mm=float(dz[i,j]),width_mm=float(width[i,j]))

    rows = []
    for gap in OPENINGS_MM:
        centered = width>gap
        fixed = width+2*abs(dz)>gap
        lower,upper = hi-gap/2,lo+gap/2
        rows.append(dict(opening_mm=gap,centered_blocked=int(centered.sum()),
                         fixed_blocked=int(fixed.sum()),additional_fixed=int((fixed & ~centered).sum()),
                         common_offset_min_mm=lower,common_offset_max_mm=upper,
                         common_offset_feasible=lower<=upper))
    return dict(schema="daedalus.separator_guide.v1",source_sha256=SOURCE,
                candidate_sha256=sha256(blob).hexdigest(),stations_m=DENSE_M,cables=NAMES,
                centered_required_mm=float(width.max()),fixed_required_mm=2*max(hi,-lo),
                shared_required_mm=hi-lo,shared_optimal_offset_mm=adjustment,
                bottom=witness(bottom.argmin()),top=witness(top.argmax()),openings=rows,
                scope="Sampled Z envelopes relative to the source path. One shared translation "
                      "minimizes the required opening across all four guides. No correction applied.")


if __name__ == "__main__":
    print(json.dumps(study(control()),indent=2,allow_nan=False))
