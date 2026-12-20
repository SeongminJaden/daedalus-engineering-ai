"""Join three orientation measurements at the same 576 bushing locations."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.measure_bushing_probe_tilt import bushings, tilt
from scripts.workcell_normal_audit import ROOT, SOURCE, EXPORT

NORMAL="05f592d75a9c3abbb711b82dc7cbf09aab1a55a90f07aeb9f7c6361704f73aaa"
DEPTH="2f5eef9fd6ca593b9ec997c8a0df5baae18a82dbe6b0c7d4a79020283832bf9b"
FIELDS=("export_face_deg","export_interpolated_deg","depth_deg")


def load(name,digest):
    b=(ROOT/name).read_bytes()
    if sha256(b).hexdigest()!=digest:
        raise ValueError("Changed orientation reference")
    return json.loads(b)


def summarize(rows,limit=5):
    counts={"".join(bits):0 for bits in product("01",repeat=3)}
    for row in rows:
        if not all(np.isfinite(row[k]) and 0<=row[k]<=180 for k in FIELDS):
            raise ValueError("Invalid tilt")
        counts["".join("1" if row[k]>limit else "0" for k in FIELDS)]+=1
    return counts


def study(path):
    original=ROOT/"complex-workcell-001.glb"
    if sha256(original.read_bytes()).hexdigest()!=SOURCE or sha256(path.read_bytes()).hexdigest()!=EXPORT:
        raise ValueError("Expected archived WEB 400 pair")
    normal=load("workcell-normal-audit-v1.json",NORMAL)
    depth=load("workcell-web-400-probe-tilt.json",DEPTH)
    refs={r["name"]:r for r in depth["per_part"] if r["variant"]=="export"}
    source,export=bushings(original),bushings(path)
    sites={(v["name"],v["site"]):v for v in normal["sites"]}
    if set(source)!=set(export) or set(source)!=set(refs) or len(sites)!=576:
        raise ValueError("Different inspection sets")
    rows=[]
    for name,part in sorted(source.items()):
        angles=tilt(export[name],part.bounds.mean(axis=0)[[0,2]])
        if (int((angles>5).sum())!=refs[name]["samples_above_5_deg"] or
                abs(angles.max()-refs[name]["max_deg"])>1e-6):
            raise ValueError(f"Depth reference mismatch for {name}")
        for j,a in enumerate(angles):
            rows.append(dict(**sites[name,j],depth_deg=float(a)))
    return dict(schema="daedalus.workcell_orientation_signals.v1",source_sha256=SOURCE,export_sha256=EXPORT,
                normal_record_sha256=NORMAL,depth_record_sha256=DEPTH,bit_order=FIELDS,threshold_deg=5,
                counts=summarize(rows),sites=rows,
                scope="One bit per tilt strictly above the threshold. No signal is treated as physical ground truth.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
