"""Retarget authored Cartesian sites independently from one fixed joint seed.

This is a deterministic static IK reference for later policy-conditioned design
comparisons. It does not prescribe an ordered motion or validate a path.
"""
import argparse
import json
import math

import numpy as np

from .arm import build_arm
from .embodiment_ik import solve_position
from .embodiment_pilot import _digest


DEFAULT_TARGETS = ((.453, .182, .025), (.454, .181, .024), (.452, .183, .025))
DEFAULT_SEED = (0., -.8, 1.4, 0., -.6, 0.)


def independent_targets(targets=DEFAULT_TARGETS, seed_q=DEFAULT_SEED,
                        tolerance_m=.001, output_limits_nm=(10.,)*6,
                        iterations_per_seed=100):
    """Solve each target from exactly the same seed, preserving failures."""
    arm = build_arm()
    seed = np.asarray(seed_q, dtype=float)
    if seed.shape != (arm.dof,) or not np.all(np.isfinite(seed)):
        raise ValueError(f"seed_q must contain {arm.dof} finite joint values")
    if not arm.within_limits(seed, tol=0.):
        raise ValueError("seed_q must be within joint limits")
    if not math.isfinite(tolerance_m) or tolerance_m <= 0:
        raise ValueError("tolerance_m must be finite and positive")
    if len(output_limits_nm) != arm.dof or not all(math.isfinite(x) and x > 0 for x in output_limits_nm):
        raise ValueError(f"Supply {arm.dof} positive finite illustrative output limits")
    if type(iterations_per_seed) is not int or not 1 <= iterations_per_seed <= 1000:
        raise ValueError("iterations_per_seed must be between 1 and 1000")
    points = [tuple(p) for p in targets]
    if not points or any(len(p) != 3 or not all(math.isfinite(x) for x in p) for p in points):
        raise ValueError("Supply one or more finite XYZ targets in metres")

    seed_list = seed.tolist()
    design_sha = _digest(arm.model_dump(mode="json"))
    rows = []
    for ordinal, point in enumerate(points):
        result = solve_position(arm, point, seed, tolerance_m,
                                output_limits_nm, iterations_per_seed, 2700.)
        target_id = _digest(["arm_base", "m", list(point)])
        rows.append(dict(ordinal=ordinal, target_id=target_id, target_m=list(point),
                         seed_q_rad=seed_list, design_sha256=design_sha,
                         status=result["position_status"], result=result))
    return dict(schema="daedalus.independent_cartesian_targets.v1",
                target_set_sha256=_digest([r["target_id"] for r in rows]),
                design_sha256=design_sha, frame="arm_base", position_unit="m",
                seed_q_rad=seed_list, seed_policy="reset_to_identical_seed_for_each_target",
                position_tolerance_m=tolerance_m, rows=rows,
                scope="Independent static position IK references. Target order does not imply a path; "
                      "collision, interpolation, timing, dynamics, policy inference and physical behavior are unassessed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=float, nargs=3, action="append",
                        help="XYZ target in metres; repeat for additional independent targets")
    args = parser.parse_args()
    try:
        print(json.dumps(independent_targets(args.target or DEFAULT_TARGETS),
                         sort_keys=True, indent=2, allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
