"""Check whether a pin-referenced depth detector is applicable to archived WEB 400."""
from hashlib import sha256
import json
import re
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_roller_uncertainty as prior
from scripts.workcell_reuse import load
from scripts.workcell_label_transfer import sample, sites

PARENT = "873f11bb416bc0e4082ade90cf5521b2c3b233466dc1ba8a77ba79797c4fc297"
LABELS = "90c1c15ced9b658ea904ef315680374547ce4fd76d9090738432de5aa13cd84a"


def evaluate(delta, valid):
    if not valid[0] or not any(valid[1:]):
        return None
    residual = delta[0] - delta[1:][valid[1:]].mean(axis=0)
    return dict(reference_count=int(sum(valid[1:])), peak_mm=float(abs(residual).max()),
                decision=prior.classify(residual[None, :], .05).item())


def scans(directory):
    raw = (prior.ROOT / "workcell-web-400-pin-retention.jsonl").read_bytes()
    parent = (prior.ROOT / "workcell-roller-uncertainty-v1.json").read_bytes()
    if sha256(raw).hexdigest() != LABELS or sha256(parent).hexdigest() != PARENT:
        raise ValueError("Changed detector or labels")
    labels = {r["site"]: r for r in map(json.loads, raw.splitlines())}
    lookup = {s[0]: s for s in sites()}
    names = [name for i in range(24) for name in
             (f"roller-{i:02d}", f"pin-{i:02d}-0", f"pin-{i:02d}-1")]
    def scan(file, key):
        data = (directory / file).read_bytes()
        if {r[key + "_sha256"] for r in labels.values()} != {sha256(data).hexdigest()}:
            raise ValueError("Changed scene")
        scene = load(data)
        depth, owners = sample(scene, points=[lookup[n] for n in names])
        return depth.reshape(24, 3, 9), owners.reshape(24, 3, 9)
    source, expected = scan("workcell.glb", "source")
    target, observed = scan("workcell_glb.low.glb", "export")
    if not np.all(expected == np.array(names).reshape(24, 3, 1)) or not np.isfinite(source).all():
        raise ValueError("Unexpected original reference")
    return labels, names, source, target, expected, observed


def study(directory):
    labels, names, source, target, expected, observed = scans(directory)
    rows = []
    for i, delta in enumerate((target - source) * 1000):
        owned = ((expected[i] == observed[i]) & np.isfinite(target[i])).all(axis=1)
        retained = [labels[n]["retained_at_three_sections"] for n in names[3*i+1:3*i+3]]
        valid = owned & np.array([True, *retained])
        fallback = evaluate(delta, valid)
        alias = valid.copy()
        alias[0] = np.isfinite(delta[0]).all() and all(
            re.sub(r"_\d+$", "", name) == names[3*i] for name in observed[i, 0])
        rows.append(dict(roller=i, roller_suffix_control=evaluate(delta, alias), owners=[sorted(set(x)) for x in observed[i]],
                         retained=retained, valid=valid.tolist(),
                         paired=fallback if valid.all() else None, available=fallback,
                         unfiltered_peak_mm=float(abs(delta[0]-delta[1:].mean(axis=0)).max())
                         if np.isfinite(delta).all() else None))
    return dict(schema="daedalus.roller_export.v1", parent_sha256=PARENT, labels_sha256=LABELS,
                cases=rows, scope="Static archived WEB 400. Nine matching owners and finite depths "
                "per patch plus three-section pin retention required. Null means unavailable. Roller suffix control normalizes numeric mesh suffixes only. "
                "0.1 mm depth gate with 0.05 mm bounded datum error. Unfiltered peak deliberately "
                "ignores ownership. No inference of true shaft alignment or physical bearing fit.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
