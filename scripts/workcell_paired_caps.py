"""Test the tray-specific chord caps under independent endpoint disks on both edges."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_edge_dropout import ROOT, command_slack, envelope, observe, registration, select, threshold


def analyze(frame, sides, extra_yaw):
    slack, radial, labels = command_slack(frame, sides, extra_yaw)
    lo, hi, i, _ = threshold(slack - .5, radial, frame.normals)
    cap = np.floor(lo * 100) / 100

    tray2 = [k for k, (tray, _) in enumerate(labels) if tray == "2"]
    tray2_lo, tray2_hi, _, _ = threshold(slack[tray2] - .5, radial, frame.normals)

    def evaluate(d):
        gaps = (slack - envelope(radial, frame.normals, d)).min(axis=1)
        limiting = int(gaps.argmin())
        return dict(chord_um=d, minimum_um=float(gaps.min()), tray2_minimum_um=float(gaps[tray2].min()),
                    tray=labels[limiting][0],
                    target=labels[limiting][1], failures=[list(labels[k]) for k in np.flatnonzero(gaps <= .5)])

    if evaluate(cap)["failures"] or not evaluate(cap+.01)["failures"]:
        raise ValueError("Grid cap disagrees with continuous bound")
    return dict(clear_um=lo, loss_um=hi, tray2_clear_um=tray2_lo, tray2_loss_um=tray2_hi,
                commands=len(labels), limiting_tray=labels[i][0],
                limiting_target=labels[i][1], cap_um=cap, extra_yaw_urad=extra_yaw*1e6,
                checks=[evaluate(d) for d in sorted({float(cap), round(float(cap)+.01, 2), 12.04, 12.25})])


def study(visual, *, candidate=False):
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    cases = []
    def capture(n,o,e,m):
        return dict(nominal=n, **observe(n,o,e,m))
    for scene, data in (("source",source), ("visual",visual)):
        frame = registration(data,candidate or scene=="source")
        sides = [select(source,data,selector=capture,opposite=b) for b in (False,True)]
        for mode, angle in (("exact",0.), ("550mm",2e-6+np.arcsin(10/550000))):
            cases.append(dict(scene=scene, reference=mode, **analyze(frame,sides,angle)))
    return dict(schema="daedalus.workcell_paired_caps.v1", source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest, collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"], cases=cases,
                scope="Fixed centers and edge associations. Independent 5 um endpoint disks on both "
                      "edges. Either chord sign. Strict 0.5 um clearance. Reference is exact or a "
                      "550 mm bar with 5 um endpoint disks and 2 urad direction error. Failure "
                      "lists identify individual worst cases, not simultaneous contact.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
