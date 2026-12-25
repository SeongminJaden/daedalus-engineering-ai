"""Compare explicit held-out landmark observations across bounded APP runs."""
import argparse
import hashlib
import json
import re
from itertools import combinations
from pathlib import Path

import numpy as np

from scripts.compare_app_landmark_registration import compare


def audit(inputs):
    if not 2 <= len(inputs) <= 8:
        raise ValueError("Expected two to eight landmark runs")
    runs, reference, frame, source = {}, None, None, None
    for raw in inputs:
        doc = json.loads(raw)
        measurement = compare(raw)
        run_id, frame_id = doc.get("run_id"), doc.get("frame_id")
        assets = doc.get("asset_sha256", {})
        if (not isinstance(run_id, str) or not run_id or run_id in runs
                or not isinstance(frame_id, str) or not frame_id
                or set(assets) != {"source", "supplied"}
                or any(not isinstance(v, str) or not re.fullmatch(r"[a-f0-9]{64}", v) for v in assets.values())):
            raise ValueError("Expected unique run ID, frame ID and asset digests")
        rows = {r["id"]: r for r in doc["landmarks"]}
        signature = {key: (r["split"], r["reference"]) for key, r in rows.items()}
        if reference is None:
            reference, frame, source = signature, frame_id, assets["source"]
        if signature != reference or frame_id != frame or assets["source"] != source:
            raise ValueError("Runs must share source, frame and exact reference landmark splits")
        runs[run_id] = dict(input_sha256=measurement["input_sha256"], supplied_sha256=assets["supplied"],
                            heldout_rigid_max_mm=measurement["results"]["rigid"]["heldout_max_mm"],
                            observed={k: r["observed"] for k, r in rows.items() if r["split"] == "heldout"})
    pairs = []
    for a, b in combinations(sorted(runs), 2):
        x, y = runs[a]["observed"], runs[b]["observed"]
        errors = {k: float(np.linalg.norm(np.array(x[k])-y[k])*1000) for k in sorted(x)}
        pairs.append(dict(runs=[a, b], heldout_delta_mm=errors, max_delta_mm=max(errors.values()),
                          rms_delta_mm=float(np.sqrt(np.mean(np.square(list(errors.values())))))))
    return dict(schema="daedalus.app_landmark_repeatability.v1", source_sha256=source, frame_id=frame,
                runs={k: {f: v for f, v in r.items() if f != "observed"} for k, r in sorted(runs.items())},
                pairs=pairs, scope="Disjoint held-out observations in a declared common metric frame. "
                                  "No pairwise alignment is applied. Provenance is declared, not verified.")


def controls():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-landmarks-synthetic-v1.json"
    base = json.loads(path.read_bytes())
    digest = lambda v: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()
    source = digest([r["reference"] for r in base["landmarks"]])
    outputs = []
    for i in range(2):
        doc = json.loads(json.dumps(base))
        if i:
            doc["landmarks"][-1]["observed"][0] += .002
        doc.update(run_id=f"synthetic-{i}", frame_id="authored-frame",
                   asset_sha256=dict(source=source, supplied=digest([r["observed"] for r in doc["landmarks"]])))
        outputs.append(json.dumps(doc, sort_keys=True).encode())
    return audit(outputs)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", type=Path, nargs="*")
    args = p.parse_args()
    print(json.dumps(audit([p.read_bytes() for p in args.runs]) if args.runs else controls(),
                     indent=2, allow_nan=False))
