"""Measure independent static Cartesian IK sensitivity to small seed changes.

Every seed candidate is reused identically for every target. This is a finite
numerical sensitivity study, not policy uncertainty or motion robustness.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .arm import build_arm
from .embodiment_independent_targets import DEFAULT_SEED, DEFAULT_TARGETS, independent_targets
from .embodiment_pilot import _digest

DATA = Path(__file__).resolve().parents[2] / "docs/physical_ai"
SOURCE = "embodiment-independent-cartesian-targets-v1.json"
SOURCE_SHA256 = "b29ca241e8d700801d8c9eff7ae2822b5872d12bf73c4d3a0ff085acbb881e3e"
STEP_RAD = 0.05
OUTSIDE_TARGET = (.85, .18, .02)


def seed_roster(seed=DEFAULT_SEED):
    values = [np.asarray(seed, dtype=float)]
    for joint in range(len(seed)):
        for sign in (-1., 1.):
            delta = np.zeros(len(seed))
            delta[joint] = sign * STEP_RAD
            values.append(np.asarray(seed, dtype=float) + delta)
    names = [joint.name for joint in build_arm().actuated_joints()]
    return [dict(seed_id=_digest(q.tolist()), changed_joint=None if index == 0 else names[(index-1)//2],
                 sign=0 if index == 0 else (-1 if index % 2 else 1),
                 delta_rad=(q-np.asarray(seed,dtype=float)).tolist(), q_rad=q.tolist())
            for index,q in enumerate(values)]


def study():
    source_path = DATA / SOURCE
    raw = source_path.read_bytes()
    source_sha = hashlib.sha256(raw).hexdigest()
    if source_sha != SOURCE_SHA256:
        raise ValueError("Independent-target source archive hash changed")
    source = json.loads(raw)
    if source["schema"] != "daedalus.independent_cartesian_targets.v1":
        raise ValueError("Unexpected source schema")
    targets = tuple(tuple(row["target_m"]) for row in source["rows"]) + (OUTSIDE_TARGET,)
    roster = seed_roster(source["seed_q_rad"])
    baseline = independent_targets(targets, source["seed_q_rad"],
                                   source["position_tolerance_m"])["rows"]
    rows = []
    for perturbation in roster:
        result = independent_targets(targets, perturbation["q_rad"],
                                     source["position_tolerance_m"])
        for ordinal, item in enumerate(result["rows"]):
            rows.append(dict(seed_id=perturbation["seed_id"], changed_joint=perturbation["changed_joint"],
                             sign=perturbation["sign"], seed_delta_rad=perturbation["delta_rad"],
                             ordinal=ordinal, target_id=item["target_id"], target_m=item["target_m"],
                             design_sha256=item["design_sha256"], status=item["status"], result=item["result"]))
    return dict(schema="daedalus.cartesian_seed_sensitivity.v1", source_sha256=source_sha,
                design_sha256=source["design_sha256"], target_set_sha256=source["target_set_sha256"],
                seed_step_rad=STEP_RAD, seeds=roster,
                baseline_rows=[dict(target_id=r["target_id"], target_m=r["target_m"],
                                    status=r["status"], result=r["result"]) for r in baseline],
                rows=rows,
                scope="Finite deterministic perturbations of one authored joint seed for independent static IK. "
                      "No learned policy, probability distribution, ordered route, collision, timing, dynamics or "
                      "physical behavior is represented.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        text = json.dumps(study(), sort_keys=True, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.write_text(text, encoding="utf-8")
        else:
            print(text, end="")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
