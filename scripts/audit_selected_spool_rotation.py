"""Measure whether the selected camera distinguishes rotation from translation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from scripts import screen_label_roll_rotation_cues as cues

ROOT = Path(__file__).resolve().parents[1]
SELECTION = ROOT / "docs/physical_ai/label-roll-camera-selection-v1.json"
SELECTION_SHA = "b4516db3542960d85a64087576c9cb451063f9e105a36d1a70097fd939d52e21"
THRESHOLD_PX = 5.0


def compare(rows):
    """Pair the same source anchor and time; never infer hidden cues."""
    groups = {}
    for r in rows:
        key = (r["time_s"], r["anchor"])
        group = groups.setdefault(key, {})
        rotation = r["rotation"]
        if rotation in group:
            raise ValueError("Duplicate anchor observation")
        group[rotation] = r
    result = []
    for (time, anchor), pair in sorted(groups.items()):
        if set(pair) != {False, True}:
            raise ValueError("Missing paired observation")
        a, b = pair[False], pair[True]
        distance = None
        if a["status"] == b["status"] == "visible":
            distance = float(np.linalg.norm(np.asarray(a["pixel_xy"]) - b["pixel_xy"]))
        result.append(dict(time_s=time, anchor=anchor, translation_status=a["status"],
                           rotation_status=b["status"], displacement_px=distance,
                           exceeds_screen=distance is not None and distance >= THRESHOLD_PX))
    return result


def report():
    raw = SELECTION.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SELECTION_SHA:
        raise ValueError("Changed camera selection")
    selection = json.loads(raw)
    selected = next((c for c in selection["candidates"] if c["name"] == selection["selected"]), None)
    if selected is None:
        raise ValueError("No selected camera")
    screen = cues.report({"selected": selected["eye_m"]})
    for key in ("source_sha256", "candidate_sha256"):
        if screen[key] != selection[key]:
            raise ValueError("Changed source or candidate")
    rows = compare(screen["views"]["selected"])
    return dict(schema="daedalus.selected_spool_rotation.v1", selection_sha256=SELECTION_SHA,
                source_sha256=screen["source_sha256"], candidate_sha256=screen["candidate_sha256"],
                camera_eye_m=selected["eye_m"], threshold_px=THRESHOLD_PX, rows=rows,
                paired_visible=sum(r["displacement_px"] is not None for r in rows),
                above_screen=sum(r["exceeds_screen"] for r in rows),
                scope="Paired source point projections at three times. The 5 px threshold is an "
                      "illustrative screening rule, not measured detection accuracy or service performance.")


if __name__ == "__main__":
    if "--worker" in sys.argv:
        result = report()
    else:
        proc = subprocess.run([sys.executable, "-m", __spec__.name, "--worker"],
                              capture_output=True, text=True, check=True, timeout=120)
        result = json.loads(proc.stdout)
    print(json.dumps(result, indent=2, allow_nan=False))
