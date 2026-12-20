"""Test the frozen midpoint screen at two new subdivision positions."""
import argparse
import json
from pathlib import Path

from scripts.seam_negative_control import ROOT, checked, study as replay
from scripts.seam_precision_screen import screen

PARENT = "a6b665948afd8567a807d4e0d94619ebda158fd01c8b83e482a90ce94a25c8ca"
FRACTIONS = (.25, .75)


def study(directory):
    prior = json.loads(checked(ROOT / "workcell-seam-precision-screen-v1.json", PARENT))
    reference = [r for r in prior["results"] if r["edge"] == 0]
    cases = []
    for fraction in FRACTIONS:
        flags = []

        def predict(points, spec):
            flags.append(screen(*points, spec["pixel_pitch_m"], spec["subrays_per_side"], spec["minimum_change"]))

        result = replay(directory, fraction=fraction, preflight=predict)
        rows = []
        for baseline, measurement, prediction in zip(reference, result["results"], flags, strict=True):
            if any(baseline[k] != measurement[k] for k in ("translation_m", "view", "mode")):
                raise ValueError("Unexpected pose")
            if not measurement["valid"]:
                status = "invalid_depth"
            else:
                alarm = measurement["status"] == "zero_alarm"
                status = ("hit" if alarm else "extra") if prediction["flag"] else ("miss" if alarm else "clear")
            rows.append(dict(**measurement, **prediction, screen_result=status))
        counts = {k: sum(r["screen_result"] == k for r in rows)
                  for k in ("invalid_depth","hit","extra","miss","clear")}
        cases.append(dict(fraction=fraction, files=result["split_files"], counts=counts, results=rows))
    return dict(schema="daedalus.seam_quarter_splits.v1", parent_sha256=PARENT, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory), indent=2, sort_keys=True, allow_nan=False))
