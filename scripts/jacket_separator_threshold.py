"""Freeze source-only gap thresholds before testing interleaved pixel phases."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.jacket_separator_camera import DATA, ROOT, NX, NZ, views

CAMERA = "128446a33beda8ef7d0cc354b08a50e5104a6bfbbe4fba5c8991c4e4364a4a88"


def widths(mask,n):
    """Use summed areas for every sixteenth-pixel origin, X first."""
    if n not in (16,32) or mask.shape != ((NX+1)*n,(NZ+1)*n):
        raise ValueError("Expected a guarded camera crop at 16 or 32 samples per pixel axis")
    integral = np.pad(mask,((1,0),(1,0))).cumsum(0,dtype=np.int32).cumsum(1,dtype=np.int32)
    area = integral[n:,n:]-integral[:-n,n:]-integral[n:,:-n]+integral[:-n,:-n]
    image = (area[:-1:n//16,:-1:n//16]*2 >= n*n).reshape(NX,16,NZ,16)
    if image[:,:,[0,-1],:].any() or not image[:,:,NZ//2,:].all():
        raise ValueError("Gap outside crop")
    if np.any((image[:,:,1:,:] != image[:,:,:-1,:]).sum(axis=2) != 2):
        raise ValueError("Disconnected gap")
    return image.sum(axis=2).min(axis=0)


def score(values,threshold):
    unseen = np.ones((16,16),dtype=bool)
    unseen[::4,::4] = False
    samples = values[unseen]
    return dict(min_px=int(samples.min()),max_px=int(samples.max()),
                flagged=int((samples<threshold).sum()),count=int(samples.size))


def study(candidate=None,n=16):
    raw = (DATA/"jacket-separator-camera-v1.json").read_bytes()
    if sha256(raw).hexdigest() != CAMERA:
        raise ValueError("Changed calibration data")
    base = json.loads(raw)
    if candidate is None:
        path = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb"
        digest = base["candidate_sha256"]
    else:
        path = candidate
        digest = sha256(path.read_bytes()).hexdigest()
    source = views(DATA/"complex-workcell-001.glb",base["source_sha256"],n)
    rows = []
    for ref,(key,a),(other,b) in zip(base["rows"],source,views(path,digest,n),strict=True):
        if key != other or key != (ref["camera_z_m"],ref["first_cable"]):
            raise ValueError("Mismatched view")
        calibration = [r["source_min_px"] for r in ref["phases"]]
        threshold = min(calibration)
        x,y = widths(a,n),widths(b,n)
        if n == 16:
            if x[::4,::4].ravel().tolist() != calibration:
                raise ValueError("Source calibration mismatch")
            if candidate is None and y[::4,::4].ravel().tolist() != [r["candidate_min_px"] for r in ref["phases"]]:
                raise ValueError("Export replay mismatch")
        s,t = score(x,threshold),score(y,threshold)
        rows.append(dict(camera_z_m=key[0],first_cable=key[1],threshold_px=threshold,
                         source=s,candidate=t,strict_separation_px=s["min_px"]-t["max_px"]))
    return dict(schema="daedalus.separator_threshold.v1",camera_sha256=CAMERA,
                comparison="WEB 400" if candidate is None else "local",candidate_sha256=digest,
                subsamples_per_axis=n,rows=rows,
                scope="Flag minimum widths strictly below the minimum across 16 source calibration phases. "
                      "Test 240 other sixteenth-pixel offsets per view. Deterministic phase sweep on the same geometry.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    parser.add_argument("--samples",type=int,choices=(16,32),default=16)
    args = parser.parse_args()
    print(json.dumps(study(args.candidate,args.samples),indent=2,allow_nan=False))
