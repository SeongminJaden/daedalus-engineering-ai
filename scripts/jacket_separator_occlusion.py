"""Bound false alerts from a partial obstruction of the projected cable gap."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.jacket_separator_polygon import DATA, ROOT, projected_crops

FUSION = "b2441efed44a16f48b1ca9df84063ec13a6e66afe437cd21055453b09ce0dce2"
BUDGETS = (0.,.25,.5,1.,4.,16.,32.,33.,36.)


def verify_open(uv):
    # Every phase includes this fixed 6 by 6 square in target-plane pixel coordinates.
    if ((uv.max(axis=1)>=[26,20]) & (uv.min(axis=1)<=[32,26])).all(axis=1).any():
        raise ValueError("Central square could intersect a projected blocker")


def controls(path,digest,view,baseline=None):
    offsets = [r["offset_xz_mm"] for r in view["source"]]
    data = []
    for i,(offset,uv,values) in enumerate(projected_crops(path,digest,offsets,view["camera_z_m"])):
        verify_open(uv)
        if baseline is not None:
            prior = view[baseline][i]
            if list(offset)!=prior["offset_xz_mm"] or not np.allclose(
                    [values.min(),values.max()],prior["area_px2"],rtol=0,atol=1e-8):
                raise ValueError("Unobstructed projection changed")
        data.append(values)
    return np.concatenate(data)


def evaluate(source,candidate,limit,budget):
    if not 0<=budget<=36 or source.shape!=candidate.shape:
        raise ValueError("Expected paired observations and a budget up to 36 square pixels")
    # A square of area B realizes the maximum loss. No obstruction realizes the minimum.
    ceiling = float(source.min())-budget
    floor = float(candidate.max())
    return dict(budget_px2=budget,source_alerts=int((source-budget<limit).sum()),
                candidate_alerts=int((candidate-budget<limit).sum()),
                additional_candidate_alerts=int(((candidate>=limit)&(candidate-budget<limit)).sum()),
                frozen_separates=floor<limit<=ceiling,robust_limit_exists=floor<ceiling,
                source_safe_limit_px2=ceiling,unobstructed_candidate_max_px2=floor)


def study(candidate=None):
    raw = (DATA/"jacket-separator-fusion-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=FUSION:
        raise ValueError("Changed camera comparison")
    prior = json.loads(raw)
    pose = (DATA/"jacket-separator-position-v1.json").read_bytes()
    if sha256(pose).hexdigest()!=prior["position_sha256"]:
        raise ValueError("Changed camera positions")
    source_digest = json.loads(pose)["source_sha256"]
    path = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb" if candidate is None else candidate
    digest = prior["candidate_sha256"] if candidate is None else sha256(path.read_bytes()).hexdigest()
    rows = []
    for view in prior["views"]:
        a = controls(DATA/"complex-workcell-001.glb",source_digest,view,"source")
        b = controls(path,digest,view,"candidate" if candidate is None else None)
        limit = view["summary"]["limit_px2"]
        rows.append(dict(camera_z_m=view["camera_z_m"],count=len(a),limit_px2=limit,
                         source_headroom_px2=float(a.min()-limit),
                         results=[evaluate(a,b,limit,v) for v in BUDGETS]))
    return dict(schema="daedalus.separator_occlusion.v1",fusion_sha256=FUSION,
                comparison="WEB 400" if candidate is None else "local",candidate_sha256=digest,
                scope="Paired counts use the same centered opaque square on both projections. Robust thresholds "
                      "allow independent visibility losses from zero to the budget at each observation.",
                views=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    print(json.dumps(study(parser.parse_args().candidate),indent=2,allow_nan=False))
