"""One axial placement for six rigid workpiece pads between opposing box teeth."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import numpy as np

from scripts import gripper_tooth_overlap as teeth

CENTERS = np.array(teeth.baseline.aperture.TEETH) * 1000
PAD_MM = 4.
ERROR_MM = .25


def fit(left, right):
    if any(s.shape != (len(CENTERS), 2) for s in (left, right)):
        return dict(status="unresolved_correspondence")
    if any(not np.isfinite(s).all() or np.any(s[:, 0] >= s[:, 1]) or
           np.any(s[:-1, 1] >= s[1:, 0]) for s in (left, right)):
        raise ValueError("Expected ordered disjoint tooth intervals")
    # Fit each complete pad at both extreme placement errors on both jaws.
    low = np.maximum(left[:, 0], right[:, 0]) + PAD_MM/2 + ERROR_MM - CENTERS
    high = np.minimum(left[:, 1], right[:, 1]) - PAD_MM/2 - ERROR_MM - CENTERS
    lower, upper = float(max(low)), float(min(high))
    return dict(status="feasible" if lower <= upper else "infeasible",
                local_pass=(low <= high).tolist(), lower_mm=lower, upper_mm=upper,
                nominal_pass=lower <= 0 <= upper,
                best_shift_mm=(lower + upper)/2 if lower <= upper else None,
                signed_margin_mm=(upper - lower)/2)


def controls():
    source = teeth.baseline.aperture.fixture()
    single = teeth.shifted(source, 3)
    return dict(source=source, single=single, opposed=teeth.shifted(single, -3, tooth=3))


def report(cases=None):
    cases = controls() if cases is None else cases
    source = cases["source"]
    rows = {}
    for name, blob in cases.items():
        prior = teeth.baseline.compare(blob, source)
        rows[name] = dict(sha256=prior["supplied_sha256"], screens=prior["screens"],
                          overlap_mm=teeth.overlap(blob), **fit(*teeth.jaw_sections(blob)))
    return dict(schema="daedalus.gripper_pad_alignment.v1", centers_mm=CENTERS.tolist(),
                pad_mm=PAD_MM, error_mm=ERROR_MM, cases=rows,
                scope="Synthetic centered cross-section. One translation along y, fixed tooth pairing. "
                      "No pressure, stability, insertion or optimizer result.")


def export(path=None):
    cases = controls()
    manifest = json.dumps(report(cases), indent=2, allow_nan=False) + "\n"
    if path is not None:
        with ZipFile(path, "x") as archive:
            for name, blob in cases.items():
                archive.writestr(ZipInfo(name + ".glb"), blob)
            archive.writestr(ZipInfo("manifest.json"), manifest)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, help="Write a new offline control archive")
    print(export(parser.parse_args().bundle), end="")
