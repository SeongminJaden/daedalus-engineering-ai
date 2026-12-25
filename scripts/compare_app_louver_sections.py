"""Compare thin-blade sections of the pinned APP louver source."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

import numpy as np

from scripts.evaluate_app_louver import section
from scripts.plan_app_input_controls import ROOT, read_pinned

PLANES = (-.15, 0., .15)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def source_bytes():
    name = "louver-16.glb"
    row = next(r for r in read_pinned("app-input-limits-v1.json")["cases"] if r["file"] == name)
    with zipfile.ZipFile(ROOT / "app-workcell-001.zip") as archive:
        blob = archive.read(name)
    if row["status"] != "verified" or digest(blob) != row["sha256"]:
        raise ValueError("Louver source digest mismatch")
    return blob


def compare(output, tolerance_mm):
    if not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Expected finite nonnegative tolerance")
    source = source_bytes()
    rows = []
    for y in PLANES:
        a, b = section(source, y), section(output, y)
        paired = a["blade_count"] == b["blade_count"] and a["blade_count"] > 0
        error = None
        if paired:
            error = 1000 * max(float(np.max(np.abs(np.asarray(a[k])-b[k])))
                               for k in ("projected_intervals_m", "top_z_m"))
        rows.append(dict(y_m=y, source_count=a["blade_count"], supplied_count=b["blade_count"],
                         max_error_mm=error, status="review_count" if not paired else
                         "within_screen" if error <= tolerance_mm else "outside_screen"))
    return dict(schema="daedalus.app_louver_sections.v1", source_sha256=digest(source),
                supplied_sha256=digest(output), tolerance_mm=tolerance_mm, sections=rows,
                scope="Projected blade bounds at three planes, spatial order only. No full surface qualification.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("--tolerance-mm", required=True, type=float)
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes(), args.tolerance_mm), indent=2, allow_nan=False))
