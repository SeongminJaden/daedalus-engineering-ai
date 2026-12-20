"""Gate a candidate measurement with paired zero and positive controls at the same pose."""
from collections import Counter
import json
import math

from scripts.replay_seam_bundle import ROOT, PIN, checked

SOURCE = "43f356534fe358742c6d78732c3723151deda663535f0314707b47f6df359420"
MODES = ("relative_first", "vertices_first", "camera_first", "both_first")


def classify(zero, positive, candidate, threshold):
    """Use raw coverage and depth validity only. Candidate labels are withheld."""
    rows = zero, positive, candidate
    if len({(r["view"],r["mode"]) for r in rows}) != 1:
        raise ValueError("Controls must share a view and arithmetic mode")
    if any(not math.isfinite(r["peak"]) or not 0 <= r["peak"] <= 1 for r in rows):
        raise ValueError("Invalid coverage")
    if not all(r["valid"] is True for r in rows):
        return "invalid_depth", None
    if zero["peak"] >= threshold:
        return "zero_alarm", None
    if positive["peak"] < threshold:
        return "positive_missed", None
    return "accepted", candidate["peak"] >= threshold


def evaluate(case, spec):
    records = case["results"]
    index = {(r["view"], r["mode"], r["file"]): r for r in records}
    expected = {(v["view_id"], mode, c["file"]) for v in spec["views"]
                for mode in MODES for c in v["cases"]}
    if set(index) != expected or len(index) != len(records):
        raise ValueError("Missing, duplicated or misplaced measurement")
    for view in spec["views"]:
        key = view["view_id"]
        zero, candidate, positive = (c["file"] for c in view["cases"])
        for mode in MODES:
            status, hit = classify(index[key,mode,zero], index[key,mode,positive],
                                   index[key,mode,candidate], spec["minimum_change"])
            yield dict(translation_m=case["translation_m"], view=key, mode=mode, file=candidate,
                       status=status, detected=hit)


def study():
    prior = json.loads(checked(ROOT / "workcell-seam-camera-relative-v1.json", SOURCE))
    spec = json.loads(checked(ROOT / "workcell-seam-diagnostics-v1.json", PIN))
    rows = [r for case in prior["cases"] for r in evaluate(case, spec)]
    return dict(schema="daedalus.seam_control_gate.v1", source_sha256=SOURCE, manifest_sha256=PIN,
                counts=dict(Counter(r["status"] for r in rows)), results=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
