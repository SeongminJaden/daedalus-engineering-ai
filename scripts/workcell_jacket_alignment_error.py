"""Compare fixed and adjustable lateral placement under axial uncertainty on WEB 400."""
from hashlib import sha256
import json

from scripts.workcell_jacket_placement_band import DATA, ROOT, WIDTH, capacity, partition

SOURCE = "8efa1002bd35e948625c1809a91757bb2e9dff32fe39e75741de94cd6fbb6c21"


def evaluate(limit,center,length):
    start = center-length/2
    def shifted(delta):
        return limit(start+delta,start+length+delta)
    bands = partition(limit,start-1,start+1,length=length)
    rows = []
    for error in (0.,.1,.25,.5,1.):
        # One rigid lateral command must clear the union of possible axial footprints.
        fixed = limit(start-error,start+length+error)
        rows.append(dict(error_mm=error,negative_capacity_mm=shifted(-error),
                         positive_capacity_mm=shifted(error),fixed_margin_mm=(fixed-WIDTH)/2))
    return dict(length_mm=length,bands=[dict(min_error_mm=b["start_mm"]-start,
                max_error_mm=b["end_mm"]-start,status=b["status"]) for b in bands],checks=rows)


def study():
    raw = (DATA/"workcell-jacket-crop-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Centered crop archive changed")
    prior = json.loads(raw)
    result = dict(schema="daedalus.jacket_alignment_error.v1",source_sha256=SOURCE,job=400,
                  center_mm=prior["center_mm"],width_mm=WIDTH,
                  scope="Blades 1 and 4. Bands allow separate shared Z shifts for each axial error. "
                        "Fixed margins use one common shift over the entire symmetric error interval.")
    for key,path in (("source",DATA/"complex-workcell-001.glb"),
                     ("export",ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb")):
        limit = capacity(path,prior[key])
        cases = [evaluate(limit,prior["center_mm"],length) for length in (3.5,4.,5.)]
        if abs(cases[-1]["checks"][0]["positive_capacity_mm"]-prior[key]["full_capacity_mm"])>1e-9:
            raise ValueError("Centered control changed")
        result[key] = dict(sha256=prior[key]["sha256"],cases=cases)
    return result


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
