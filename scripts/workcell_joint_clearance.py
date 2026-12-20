"""Bound simultaneous allowance losses under one chord and a common tray yaw error."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_command_witness import rotate
from scripts.workcell_edge_dropout import (ROOT, TARGETS, command_slack, edge_reference,
                                           envelope, observe, registration, select)


def signed_support(v, normals, angle):
    """Maximum projection along the arc from zero to the signed endpoint."""
    mid = rotate(v, angle/2)
    return normals@(mid-v) + envelope(mid, normals, 2*np.linalg.norm(v)*np.sin(abs(angle)/4))


def analyze(frame, sides, limit):
    bar = 2e-6 + np.arcsin(10/550000)
    _, radial, labels = command_slack(frame, sides)
    phi = 2*np.arcsin(limit/(2*np.linalg.norm(radial)))
    levers, baseline, widths = [], [], []
    start = 0
    for group, center, _, commands in frame.trays:
        edges = [s[str(group)] for s in sides]
        rotation, half = edge_reference(edges, 5.)
        widths.append(half + bar)
        for j, target in enumerate(TARGETS):
            i = start + 2*j
            lever = (edges[0]["nominal"][target]-center)@rotation*1e6
            levers.append(lever)
            baseline.append(frame.slack[i]-frame.normals@(lever-(frame.commands[i]-center)*1e6))
        start += len(commands)
    width = min(widths)
    rows = []
    for sign in (-1, 1):
        translation = rotate(radial, sign*phi)-radial
        bound = signed_support(radial,frame.normals,sign*phi)
        for direction in (-1, 1):
            possible, observed = [], []
            worst = np.inf
            for label, v, gap in zip(labels, levers, baseline, strict=True):
                motion = signed_support(v, frame.normals, direction*width) if np.linalg.norm(v) else 0.
                lower = (gap-bound-motion).min()
                delta = rotate(v,direction*width)-v + translation
                actual = (gap-frame.normals@delta).min()
                if actual < lower-1e-8:
                    raise ValueError("Witness violates arc bound")
                if lower <= .5:
                    possible.append(list(label))
                if actual <= .5:
                    observed.append(list(label))
                worst = min(worst,actual)
            rows.append(dict(chord_angle_rad=sign*phi, shift_um=translation.tolist(),
                             yaw_rad=direction*width, possible=possible, simultaneous=observed,
                             minimum_um=worst))
    return dict(chord_um=limit, upper=max(len(r["possible"]) for r in rows),
                witnessed=max(len(r["simultaneous"]) for r in rows), quadrants=rows)


def study(visual, *, candidate=False):
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    cases = []
    def capture(n,o,e,m):
        return dict(nominal=n, **observe(n,o,e,m))
    for scene,data in (("source",source), ("visual",visual)):
        frame = registration(data,candidate or scene=="source")
        sides = [select(source,data,selector=capture,opposite=b) for b in (False,True)]
        for limit in (12.03,12.04,12.25):
            cases.append(dict(scene=scene, **analyze(frame,sides,limit)))
    return dict(schema="daedalus.workcell_joint_clearance.v1",source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest,collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"],cases=cases,
                scope="One translation chord and one shared yaw increment about fixed tray centers. "
                      "Common yaw range is the intersection of paired-edge bounds with 5 um endpoint "
                      "disks plus 550 mm bar uncertainty and 2 urad direction error. Loss means "
                      "clearance at most 0.5 um. Upper counts bound each sign quadrant independently.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
