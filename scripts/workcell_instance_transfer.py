"""Separate owner mismatches from first-hit depth changes on the same pixel grid."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import numpy as np

from scripts import workcell_instance_pixels as pixels

PARENT = "71b81e33d5df50c5157a6faf1354e52174e89c9e39ecf07b22585643ce3d263d"
EXPORT = "89ed5d99dfe970c26dd88b38ea7765fd3dc024348ec39515360fcddfe9d5b7b1"


def normalize(owners):
    return np.array([re.sub(r"_\d+$","",n) for n in owners.flat]).reshape(owners.shape)


def compare(reference, trial, names):
    z,source = reference
    depth,owner = trial
    usable = np.isfinite(z) & (source==names[:,None])
    seen = np.isfinite(depth)
    match = owner==source
    close = np.zeros_like(seen)
    valid = usable & seen
    close[valid] = abs(z[valid]-depth[valid])<=.0005
    return dict(excluded=int((~usable).sum()),miss=int((usable & ~seen).sum()),
                both_pass=int((valid & match & close).sum()),
                owner_only_failure=int((valid & ~match & close).sum()),
                depth_only_failure=int((valid & match & ~close).sum()),
                both_fail=int((valid & ~match & ~close).sum()))


def study(export):
    prior = pixels.archive("workcell-instance-pixels-v1.json",PARENT)
    manifest = pixels.archive("workcell-reuse-001.json",prior["manifest_sha256"])
    root = pixels.labels.ROOT
    points = list(pixels.labels.sites())
    names = np.array([q[0] for q in points])
    coords = np.array([q[1:] for q in points])*1000
    widths = [c["width_px"] for c in prior["cases"]]
    rays = np.concatenate([pixels.offsets(coords,w) for w in widths],axis=1)
    views = {}
    for key,path,digest in (("flat",root/"complex-workcell-001.glb",manifest["source_sha256"]),
                            ("shared",root/"workcell-reuse-001.glb",manifest["sha256"]),
                            ("export",export,EXPORT)):
        raw = path.read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Unexpected scene")
        depth,owner = pixels.labels.sample(pixels.labels.load(raw),points=points,offsets=rays/1000)
        views[key] = list(zip(np.split(depth,len(widths),axis=1),
                              np.split(normalize(owner),len(widths),axis=1)))
    cases = []
    for i,width in enumerate(widths):
        ref = views["flat"][i]
        row = dict(width_px=width,queries=int(ref[0].size))
        for key in ("shared","export"):
            row[key] = compare(ref,views[key][i],names)
        z,source = ref
        depth,owner = views["export"][i]
        same = (source==names[:,None]) & (owner==source) & np.isfinite(depth) & np.isfinite(z)
        gap = np.zeros_like(z)
        gap[same] = depth[same]-z[same]
        row["depth_witnesses"] = [dict(site=str(names[j]),phase=int(k//9),patch=int(k%9),
                                       signed_mm=float(gap[j,k]*1000))
                                  for j,k in np.argwhere(abs(gap)>.0005)]
        row["export_by_family"] = {}
        for family in sorted({name.split("-")[0] for name in names}):
            mask = np.char.startswith(names,family+"-")
            row["export_by_family"][family] = compare(tuple(a[mask] for a in ref),
                tuple(a[mask] for a in views["export"][i]),names[mask])
        cases.append(row)
    return dict(schema="daedalus.instance_transfer.v1",parent_sha256=PARENT,
                export_sha256=EXPORT,cases=cases,scope="Archived WEB 400 versus flat input. "
                "Shared input is an offline control. Exclude wrong or missing flat owners. "
                "Strip numeric mesh suffixes. Depth agreement within 0.5 mm does not prove identity.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
