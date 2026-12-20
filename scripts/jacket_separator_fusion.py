"""Test calibrated single and dual views of gap 1–2 with unknown subpixel phases."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts.jacket_separator_polygon import CONTROLS, DATA, ROOT, inspect

POLYGON = "f00f0a583baef9217feb02db6371de98c9c88900786009e93235a3fcc6442868"
PHASES = 240


def fuse(first,second):
    """Count every ordered phase pair at each common camera translation."""
    either = both = 0
    for a,b in zip(first,second,strict=True):
        if a["offset_xz_mm"]!=b["offset_xz_mm"]:
            raise ValueError("Camera positions differ")
        x,y = a["alerts"],b["alerts"]
        if not (0<=x<=PHASES and 0<=y<=PHASES):
            raise ValueError("Invalid phase count")
        either += PHASES**2-(PHASES-x)*(PHASES-y)
        both += x*y
    return dict(phase_pairs=len(first)*PHASES**2,either_alerts=either,both_alerts=both)


def summary(source,candidate,limit):
    low = min(source,key=lambda r:r["area_px2"][0])
    high = max(candidate,key=lambda r:r["area_px2"][1])
    a,b = low["area_px2"][0],high["area_px2"][1]
    return dict(limit_px2=limit,min_source_px2=a,max_candidate_px2=b,
                min_source_offset_mm=low["offset_xz_mm"],max_candidate_offset_mm=high["offset_xz_mm"],
                separation_px2=a-b,frozen_limit_separates=b<limit<=a,
                source_alerts=sum(r["alerts"] for r in source),
                candidate_alerts=sum(r["alerts"] for r in candidate),trials=len(source)*PHASES)


def study(candidate=None):
    raw = (DATA/"jacket-separator-position-v1.json").read_bytes()
    old = (DATA/"jacket-separator-polygon-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=CONTROLS[16] or sha256(old).hexdigest()!=POLYGON:
        raise ValueError("Changed projection controls")
    base,prior = json.loads(raw),json.loads(old)
    path = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb" if candidate is None else candidate
    digest = base["candidate_sha256"] if candidate is None else sha256(path.read_bytes()).hexdigest()
    offsets = [r["offset_xz_mm"] for r in base["rows"]]
    reports = []
    for view in base["views"]:
        if view["first_cable"]!=1:
            continue
        z,limit = view["camera_z_m"],view["limit_px2"]
        s = inspect(DATA/"complex-workcell-001.glb",base["source_sha256"],offsets,limit,camera_z=z)
        t = inspect(path,digest,offsets,limit,camera_z=z)
        if z==.0915:
            for key,rows in (("source",s),("candidate",t)):
                if key=="candidate" and candidate is not None:
                    continue
                for r,p in zip(rows,prior[key],strict=True):
                    if r["alerts"]!=p["alerts"] or r["offset_xz_mm"]!=p["offset_xz_mm"]:
                        raise ValueError("Existing polygon result changed")
        reports.append(dict(camera_z_m=z,summary=summary(s,t,limit),source=s,candidate=t))
    return dict(schema="daedalus.separator_fusion.v1",position_sha256=CONTROLS[16],polygon_sha256=POLYGON,
                comparison="WEB 400" if candidate is None else "local",candidate_sha256=digest,views=reports,
                source=fuse(*(v["source"] for v in reports)),candidate=fuse(*(v["candidate"] for v in reports)),
                scope="Direct projected area. Cartesian product of 240 phases per camera at each shared "
                      "translation. Counts enumerate scenarios without a probability model.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    print(json.dumps(study(parser.parse_args().candidate),indent=2,allow_nan=False))
