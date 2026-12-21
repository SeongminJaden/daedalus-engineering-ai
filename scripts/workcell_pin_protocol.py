"""Replay a fixed two-site deck check under yaw, missing readings and corner faults."""
from collections import Counter
from hashlib import sha256
import json

import numpy as np

from scripts import workcell_pin_yaw_vote as vote
from scripts import workcell_pin_redundancy as refs

YAW = "b47fad99e99f33df55d01134019e9af56e6f4979ceca2c5b128ded6d1f39a5d3"
STAGGER = "da5595b9a7382348826f8e6f602ef92d9db1d87f7c4c6a8cb2c693ab6bf6741e"


def decide(mean, median, available, corner_ok):
    if not corner_ok:
        return "reject_corner"
    if sum(available) < 2:
        return "abstain"
    if sum(abs(mean[available]) <= 1.) >= 2:
        return "accept_mean"
    if sum(abs(median[available]) <= 1.) >= 2:
        return "accept_median"
    return "abstain"


def study():
    raw = (refs.ROOT / "workcell-pin-stagger-v1.json").read_bytes()
    if sha256(raw).hexdigest() != STAGGER:
        raise ValueError("Changed staggered sites")
    sites = np.array(json.loads(raw)["sites_xz_m"])
    deck = np.array(json.loads(raw)["heights_mm"])
    tilt = refs.fault.tilt
    corners = tilt.inputs()[0]
    yaw = refs.cases("yaw-vote", YAW)
    rows = []
    for i, case in enumerate(refs.cases("reference-fault", refs.FAULT)):
        measured = corners.copy()
        measured[:, case["indices"]] += case["bias_mm"]
        plane = tilt.calibrate(measured)["plane"]
        counts = Counter()
        for row in yaw:
            centers, _ = vote.area.yaw.transform(sites, row["degrees"])
            points = centers + np.array(row["shift_mm"]) / 1000
            residual = deck - 740 - plane @ tilt.design(points).T
            for name, idx in (("source", 0), ("export", 2)):
                for sample in row[name]["samples"]:
                    if sample["n"] not in (256, 512):
                        continue
                    mean = residual[idx] + [sample["mean_mm"], 0, 0]
                    median = residual[idx] + [sample["median_mm"], 0, 0]
                    for omit in (-1, 0, 1, 2):
                        result = decide(mean, median, np.arange(3) != omit, case["corner_accept"])
                        counts[result] += 1
        rows.append(dict(parent_index=i, failed_layouts=case["failed_layouts"], counts=counts))
    return dict(schema="daedalus.pin_protocol.v1", yaw_sha256=YAW, stagger_sha256=STAGGER,
                fault_sha256=refs.FAULT, cases=rows,
                scope="28 signed angles, source and export scored individually, 256 and 512 grids, "
                "complete and each single omission. Fourth corner veto then two mean votes or two "
                "median votes within 1 mm. All remaining cases abstain. Parent failed layouts are "
                "counterfactual risk labels. No downstream images changed or hardware measured.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
