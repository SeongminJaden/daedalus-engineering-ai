"""Test a noncollinear check mark against uniform scale and endpoint displacement."""
import json
import math
import numpy as np

from scripts.workcell_mark_sampling import mark_errors, read, SEED
from scripts.workcell_mark_scale import calibrate, displacement, fixture

PARENT = "2be6aa9e5d4d85236130d62b86e84b8371a567d783cf0e404661a6398b05bb20"
SPAN = 140000.
LIMIT = 5*(1+math.sqrt(2))


def mismatch(points):
    """Predict the third mark half a baseline clockwise from the midpoint."""
    a,b,c = np.moveaxis(points,1,0)
    half = (b-a)/2
    prediction = (a+b)/2 + half[:,::-1]*[1,-1]
    return np.linalg.norm(c-prediction,axis=1)


def study():
    parent = json.loads(read("workcell-mark-spacing-400.json",PARENT))
    _,names,arms,offsets,normals,support = fixture()
    centre = np.array([0,15000])
    rows = []
    for width in (2048,4096):
        phases, check = mark_errors(width,2,[[0,-SPAN/2]],SEED+1)
        for kind, left, right, ppm in (
            ("scale_only",0,0,1000),("symmetric",-70,70,0),
            ("right_small",0,20,0),("right_large",0,140,0),("left_large",-140,0,0)):
            pair = np.array([[-SPAN/2+left,0],[SPAN/2+right,0]])
            _, err = mark_errors(width,2,pair)
            points = np.concatenate((pair+err,check+[0,-SPAN/2]),axis=1)+centre
            score = mismatch(points*(1+ppm*1e-6))
            rejected = score>LIMIT
            residual = calibrate(err+[[left,0],[right,0]],SPAN,centre,ppm,True)
            command = offsets+displacement(residual*1e-6,SPAN*1e-6,arms)
            gaps = ((support-command@normals.T).min(axis=2)-.00998)*1e6
            contact = gaps<=0
            count = int(contact.sum())
            if kind=="symmetric":
                ref = next(c for c in parent["cases"] if c["width_px"]==width
                           and c["estimate_scale"] and c["spacing_error_um"]==140)
                if count != ref["contacts"]:
                    raise ValueError("Spacing control changed")
            rows.append(dict(width_px=width, case=kind, endpoint_shift_um=[left,right], ppm=ppm,
                             rejected_phases=int(rejected.sum()), contacts=count,
                             accepted_contacts=int(contact[~rejected].sum()),
                             score_range_um=[float(score.min()),float(score.max())]))
    return dict(schema="daedalus.workcell_third_mark.v1",parent_sha256=PARENT,
                phase_count=len(phases), sites=len(names), threshold_um=LIMIT, cases=rows,
                scope="Noisy synthetic points. Third mark 70 mm below baseline, separate noise seed. "
                      "Rejection uses image geometry only. Collision labels evaluate the two-mark command. "
                      "A residual cannot identify which point moved or detect a common similarity transform.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
