"""Replay WEB 400 deck checks with missing or correlated interior observations."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_pin_reference_fault as fault

ROOT = fault.tilt.prior.ROOT
BACKUP = "5311c048ec2d6921d50218f41d232f4f264487e430411ff74e1d1d86173e8118"
FAULT = "746aee8c14a25ecda95d5417d40add3226d14fc5676f9b968e3e702885bbc8c6"


def cases(name, digest):
    raw = (ROOT / f"workcell-pin-{name}-v1.json").read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Changed reference study")
    return json.loads(raw)["cases"]


def vote(residual):
    # A site must pass on every asset. Missing rays cannot vote.
    return bool(np.count_nonzero(np.all(abs(residual) <= 1., axis=0)) >= 2)


def study(directory):
    sites = [r for r in cases("backup", BACKUP) if r["left_roller"] in (4, 11, 20)
             and r["width_mm"] == 2 and r["nominal_margin_mm"] > 0]
    points = np.array([r["center_m"] for r in sites])
    if points.shape != (3, 2) or not np.array_equal(points[1], fault.CENTER[0]):
        raise ValueError("Missing interior sites")
    label = json.loads((ROOT / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    ray = fault.tilt.vertical.reference
    src = ray(directory / "workcell.glb", label["source_sha256"], points)
    out = ray(directory / "workcell_glb.low.glb", label["export_sha256"], points)
    heights = np.stack([src, src, out])
    refs = fault.tilt.inputs()[0]
    rows = []
    for i, case in enumerate(cases("reference-fault", FAULT)):
        measured = refs.copy()
        measured[:, case["indices"]] += case["bias_mm"]
        fit, _, middle, ok, _ = fault.checks(measured, heights[:, 1])
        if ok != case["corner_accept"] or not np.allclose(middle, case["center_mm"], rtol=0, atol=1e-8):
            raise ValueError("Different corner replay")
        errors = heights - 740 - fit @ fault.tilt.design(points).T
        blocked = [ok and vote(np.delete(errors, j, axis=1)) for j in range(3)]
        rows.append(dict(parent_index=i, failed_layouts=case["failed_layouts"],
                         clean=ok and vote(errors), blocked=blocked,
                         minus5=ok and vote(errors - 5), plus5=ok and vote(errors + 5)))
    return dict(schema="daedalus.pin_redundancy.v1", backup_sha256=BACKUP, fault_sha256=FAULT,
                sites_xz_m=points.tolist(), heights_mm=heights.tolist(), cases=rows,
                scope="Require fourth corner and two interior sites within 1 mm on all assets. "
                "Blocked flags omit one site in order. Signed 5 mm offsets affect all three interior "
                "point readings only. Layout failures inherit the unchanged parent plane and inspection.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
