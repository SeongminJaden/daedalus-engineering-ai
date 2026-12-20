"""Compare integrated opening area and minimum apparent width on identical rays."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.jacket_separator_threshold import DATA, ROOT, NX, NZ, views, widths

REFERENCE = "6a8aa8df85072f185841488176cd01d911b8af213dcc4b7dfdebe5165e50c84a"


def areas(mask,n):
    """Integrate fractional visibility over the moving crop in pixel equivalents."""
    if n not in (16,32) or mask.shape != ((NX+1)*n,(NZ+1)*n):
        raise ValueError("Invalid camera sampling")
    sums = np.pad(mask,((1,0),(1,0))).cumsum(0,dtype=np.int32).cumsum(1,dtype=np.int32)
    i = np.arange(16)[:,None]*(n//16)
    j = np.arange(16)*(n//16)
    x,z = i+NX*n,j+NZ*n
    return (sums[x,z]-sums[i,z]-sums[x,j]+sums[i,j])/(n*n)


def evaluate(area,width,area_floor,width_floor):
    test = np.ones((16,16),dtype=bool)
    test[::4,::4] = False
    values = area[test]
    narrow = width[test] < width_floor
    reduced = values < area_floor
    return dict(area_range_px2=[float(values.min()),float(values.max())],
                width_alerts=int(narrow.sum()),area_alerts=int(reduced.sum()),
                area_only=int((reduced & ~narrow).sum()),width_only=int((narrow & ~reduced).sum()),
                area_alerts_with_one_px2_guard=int((values < area_floor-1).sum()))


def study(candidate=None):
    raw = (DATA/"jacket-separator-threshold-v1.json").read_bytes()
    if sha256(raw).hexdigest() != REFERENCE:
        raise ValueError("Changed width archive")
    ref = json.loads(raw)
    camera = (DATA/"jacket-separator-camera-v1.json").read_bytes()
    if sha256(camera).hexdigest() != ref["camera_sha256"]:
        raise ValueError("Changed camera archive")
    source_digest = json.loads(camera)["source_sha256"]
    if candidate is None:
        path = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb"
        digest = ref["candidate_sha256"]
    else:
        path = candidate
        digest = sha256(path.read_bytes()).hexdigest()
    floors, rows = {}, []
    for n in (16,32):
        src = views(DATA/"complex-workcell-001.glb",source_digest,n)
        for baseline,(key,a),(other,b) in zip(ref["rows"],src,views(path,digest,n),strict=True):
            if key != other or key != (baseline["camera_z_m"],baseline["first_cable"]):
                raise ValueError("Unpaired views")
            x,y = areas(a,n),areas(b,n)
            if n == 16:
                floors[key] = float(x[::4,::4].min())
            floor = floors[key]
            s,t = (evaluate(v,widths(m,n),floor,baseline["threshold_px"]) for v,m in ((x,a),(y,b)))
            if n == 16 and candidate is None and any(v["width_alerts"] != baseline[k]["flagged"]
                                                    for v,k in ((s,"source"),(t,"candidate"))):
                raise ValueError("Width control changed")
            rows.append(dict(camera_z_m=key[0],first_cable=key[1],samples_per_axis=n,
                             floor_px2=floor,source=s,candidate=t,
                             separation_px2=s["area_range_px2"][0]-t["area_range_px2"][1]))
    return dict(schema="daedalus.separator_area.v1",threshold_sha256=REFERENCE,
                comparison="WEB 400" if candidate is None else "local",candidate_sha256=digest,
                scope="Freeze the minimum visible area over 16 source phases at 16 samples per axis. "
                      "Flag strictly smaller openings at 240 other phases. Guard subtracts one pixel equivalent.",
                rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    print(json.dumps(study(parser.parse_args().candidate),indent=2,allow_nan=False))
