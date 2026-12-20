"""Stress the frozen area threshold with integer crop registration errors."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.jacket_separator_area import DATA, ROOT, NX, NZ, views

AREA_SHA = "3ac672c0436e61ed09d92e498b31351bf7b4955eaeee35e6c24fe69e4ff91367"
BORDER = 8


def sweep(mask,n):
    """Return 17 by 17 translated crops, each evaluated at 240 noncalibration phases."""
    side = 2*BORDER+1
    if n not in (16,32) or mask.shape != ((NX+side)*n,(NZ+side)*n):
        raise ValueError("Unexpected expanded crop")
    sums = np.pad(mask,((1,0),(1,0))).cumsum(0,dtype=np.int32).cumsum(1,dtype=np.int32)
    origins = np.arange(side*16)*(n//16)
    i,j = origins[:,None],origins[None,:]
    x,z = i+NX*n,j+NZ*n
    area = (sums[x,z]-sums[i,z]-sums[x,j]+sums[i,j])/(n*n)
    test = np.ones((16,16),dtype=bool)
    test[::4,::4] = False
    return area.reshape(side,16,side,16).transpose(0,2,1,3)[:,:,test]


def summarize(values,limit):
    alerts = (values < limit).sum(axis=2)
    mid = alerts[BORDER,BORDER]
    other = np.argwhere(alerts != mid)
    witness = None
    if len(other):
        shifts = other-BORDER
        i,j = other[np.argmin(np.abs(shifts).sum(axis=1))]
        witness = dict(offset_px=[int(i-BORDER),int(j-BORDER)],alerts=int(alerts[i,j]))
    boxes = []
    for r in (0,1,2,4,5,6,7,8):
        box = alerts[BORDER-r:BORDER+r+1,BORDER-r:BORDER+r+1]
        boxes.append(dict(radius_px=r,alerts=int(box.sum()),samples=int(box.size*240),
                          min_alerts_at_one_offset=int(box.min()),max_alerts_at_one_offset=int(box.max())))
    return dict(nearest_count_change=witness,boxes=boxes,
                positive_x_alerts_z_zero=alerts[BORDER:,BORDER].tolist())


def study(candidate=None):
    raw = (DATA/"jacket-separator-area-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=AREA_SHA:
        raise ValueError("Changed area calibration")
    ref = json.loads(raw)
    if candidate is None:
        path = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb"
        digest = ref["candidate_sha256"]
    else:
        path = candidate
        digest = sha256(path.read_bytes()).hexdigest()
    source = DATA/"complex-workcell-001.glb"
    rows = []
    for n in (16,32):
        controls = [r for r in ref["rows"] if r["samples_per_axis"] == n]
        src = views(source,"7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b",n,border=BORDER)
        for row,(key,a),(other,b) in zip(controls,src,views(path,digest,n,border=BORDER),strict=True):
            if key != other or key != (row["camera_z_m"],row["first_cable"]):
                raise ValueError("View changed")
            limit = row["floor_px2"]-1
            out = dict(samples_per_axis=n,camera_z_m=key[0],first_cable=key[1],limit_px2=limit)
            for label,mask in (("source",a),("candidate",b)):
                values = sweep(mask,n)
                center = values[BORDER,BORDER]
                if label=="source" or candidate is None:
                    if [center.min(),center.max()] != row[label]["area_range_px2"]:
                        raise ValueError("Unshifted crop changed")
                out[label] = summarize(values,limit)
            rows.append(out)
    return dict(schema="daedalus.separator_registration.v1",area_sha256=AREA_SHA,
                comparison="WEB 400" if candidate is None else "local",candidate_sha256=digest,
                scope="Fixed cameras. X and Z crop shifts on the inspection plane in 0.1 mm pixels. "
                      "Nested integer boxes include 240 phases per offset. Nearest change uses Manhattan distance.",
                rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    print(json.dumps(study(parser.parse_args().candidate),indent=2,allow_nan=False))
