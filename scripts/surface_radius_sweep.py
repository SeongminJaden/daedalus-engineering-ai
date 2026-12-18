"""Test whether geometric contact shifts survive changes in ball radius."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.evaluate_app_surface import sample_residuals
from scripts.surface_ball_probe import DOCS, study


def compare(previous, current):
    if current["radius_mm"] <= previous["radius_mm"]:
        raise ValueError("Radii must increase")
    for field in ("grid", "offset", "order"):
        if current[field] != previous[field]:
            raise ValueError("Probe registration differs")
    if current["cases"].keys() != previous["cases"].keys():
        raise ValueError("Unpaired surface")
    lifts = {}
    for key, case in current["cases"].items():
        before = previous["cases"][key]
        if before["sha256"] != case["sha256"]:
            raise ValueError("Changed surface digest")
        tips = np.array([before["contact_tip_mm"], case["contact_tip_mm"]])
        if tips.shape != (2, np.prod(current["grid"])) or not np.isfinite(tips).all():
            raise ValueError("Incomplete contact series")
        lift = (tips[1]-tips[0])*1000
        if lift.min() < -1e-5:
            raise ValueError("Larger ball dropped below the smaller ball")
        lifts[key] = lift
    return {key:dict(rms_change_um=float(np.sqrt(np.mean((values-lifts["source"])**2))),
                     max_abs_change_um=float(np.max(abs(values-lifts["source"]))))
            for key,values in lifts.items() if key != "source"}


def sweep(root):
    path = DOCS/"surface-ball-388.json"
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != "0aae50072d3c63a2e2309fdaa3b206e3da3e7509605f85fdf2252fb096d40293":
        raise ValueError("Ball control digest mismatch")
    first = json.loads(raw)
    if first["radius_mm"] != 5:
        raise ValueError("Expected 5 mm control")
    point = []
    for key, filename in (("source", "surface-128-512.glb"), ("returned", "surface-128-512_glb.low.glb")):
        blob = (root/"surface-web-001"/filename).read_bytes()
        if sha256(blob).hexdigest() != first["cases"][key]["sha256"]:
            raise ValueError("Changed WEB source or return")
        residual, missing, ambiguous = sample_residuals(blob)
        if missing or ambiguous:
            raise ValueError("Incomplete point reference")
        point.append(residual)
    point_delta = (point[1]-point[0])*1000
    previous = first
    rows = []
    for radius in (5, 10, 20):
        record = first if radius == 5 else study(root, radius)
        delta = None if radius == 5 else compare(previous, record)
        cases = record["cases"]
        ball_delta = np.subtract(cases["returned"]["contact_tip_mm"], cases["source"]["contact_tip_mm"])*1000
        index = int(np.argmax(abs(ball_delta-point_delta)))
        if abs(abs(ball_delta[index]-point_delta[index])-record["max_change_difference_um"]) > .000011:
            raise ValueError("Rounded series and recorded maximum disagree")
        witness = dict(index=index, point_um=float(point_delta[index]), ball_um=float(ball_delta[index]))
        rows.append(dict(witness=witness, radius_mm=radius, versus_previous=delta,
                         max_difference_from_point_um=record["max_change_difference_um"],
                         sign_reversals=record["sign_reversals"],
                         cases={key:{k:v for k,v in data.items() if k!="contact_tip_mm"}
                                for key,data in record["cases"].items()}))
        previous = record
    return dict(schema="daedalus.surface_radius.v1", control_sha256=sha256(raw).hexdigest(),
                grid=first["grid"], offset=first["offset"], order=first["order"], rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(sweep(parser.parse_args().root), indent=2, sort_keys=True, allow_nan=False))
