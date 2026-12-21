"""Test pin retention on every integer sampling phase of archived WEB 400 depth crops."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.evaluate_workcell_pin_relief import evaluate, relief_mm

ROOT = Path(__file__).resolve().parents[1]/"docs/physical_ai"
RASTER = "77a5c4203b3039a016d437f35edd63e36716c8b72abb2be639a1301b7ddeb5ab"
LABELS = "90c1c15ced9b658ea904ef315680374547ce4fd76d9090738432de5aa13cd84a"


def sweep(images,truth,names,threshold,trim,stride):
    crop = slice(trim,-trim or None)
    patches = images[:,:,crop,crop]
    h,w = patches.shape[-2:]
    if min(h,w)<=0 or stride<1 or h%stride or w%stride:
        raise ValueError("Expected equal counts across phases")
    phases = []
    for row,col in product(range(stride),repeat=2):
        present,removed,export = relief_mm(patches[:,:,row::stride,col::stride])>threshold
        phases.append(dict(row=row,col=col,source_misses=int((~present).sum()),
                           removal_false_alarms=int(removed.sum()),
                           false_positive=names[export & ~truth].tolist(),
                           false_negative=names[~export & truth].tolist()))
    return dict(trim=trim,stride=stride,rays_per_site=h*w//stride**2,phases=phases)


def study():
    raster = ROOT/"workcell-web-400-pin-rasters.npz"
    labels = ROOT/"workcell-web-400-pin-retention.jsonl"
    if sha256(raster.read_bytes()).hexdigest()!=RASTER or sha256(labels.read_bytes()).hexdigest()!=LABELS:
        raise ValueError("Unexpected inspection inputs")
    threshold = float(evaluate(raster,labels)["threshold_mm"])
    truth = np.array([json.loads(line)["retained_at_three_sections"] for line in labels.read_text().splitlines()])
    with np.load(raster,allow_pickle=False) as data:
        images = np.stack([data[k] for k in ("source_y_m","removed_y_m","export_y_m")])
        cases = [sweep(images,truth,data["site"],threshold,t,s) for t in (0,8,12) for s in (1,2,4,8)]
        return dict(schema="daedalus.pin_stride.v1",raster_sha256=RASTER,labels_sha256=LABELS,
                    native_pitch_mm=float(data["pitch_m"])*1000,threshold_mm=threshold,cases=cases,
                    scope="Fixed native full-frame control threshold. Point subsampling at integer phases "
                    "relative to each crop. Export truth is three-section retention only. "
                    "No sensor blur, area averaging, pose error or mechanical fit test.")


if __name__=="__main__":
    print(json.dumps(study(),separators=(",",":"),allow_nan=False))
