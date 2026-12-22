"""Replay archived two-observation fits with idealized adoption before command three."""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from . import embodiment_behavior_clone_detour_wall_two_observations as fit

SOURCE = ("embodiment-behavior-clone-detour-wall-two-observations-v1.json",
          "46bca532e344078f930eeb02748ff2fe3a2b07ce96ed18e58fa74fdcd54bf62c")


def verify(run, reference, row):
    rounded = np.rint(np.asarray(run["motion"]["control_tick_q_rad"][1:3])/.0001)*.0001
    if (rounded.tolist() != row["observations_rad"]
            or [c["applied_nm"] for c in run["commands"][:2]] != row["applied_nm"]
            or run["commands"][:2] != reference["commands"][:2]
            or run["commands"][2]["update_state"] != reference["commands"][2]["update_state"]
            or run["command_reference_sha256"] != reference["command_reference_sha256"]
            or [c["controller_payload_kg"] for c in run["commands"]] != [.25]*2+[row["two_interval_kg"]]*23):
        raise ValueError("Two-interval evidence or adoption mismatch")


def study():
    control = fit.swap.exact.control
    matrix = control.matrix
    source = matrix.load(*SOURCE)
    exact = matrix.load(*fit.swap.SOURCE)
    previous = matrix.load(*control.SOURCE)
    one = {"thin": matrix.load(*matrix.THIN)["run"], "thick": previous["thick"]["run"],
           "nominal": matrix.load(*matrix.replay.wall.SOURCE)["deterministic_evidence"]["run"]}
    runs, outcomes, pairs, all_runs = {}, {}, {}, {}
    with ProcessPoolExecutor(max_workers=2) as pool:
        inputs = [(case, source["rows"][case]["two_interval_kg"]) for case in one]
        for case,(run,metrics) in zip(one,pool.map(control.endpoint,inputs)):
            verify(run,one[case],source["rows"][case])
            cases = {"one":one[case], "two":run, "exact":exact["exact_runs"][case]}
            pairs[case] = matrix.common_samples(cases)
            all_runs.update({f"{case}_{label}": trial for label,trial in cases.items()})
            runs[case] = run
            outcomes[case] = dict(one=exact["estimate_outcomes"][case], two=metrics, exact=exact["exact_outcomes"][case])
    return matrix.seal(dict(schema="daedalus.bc_detour_wall_two_replay.v1",source_sha256=SOURCE[1],
        exact_controls_sha256=fit.swap.SOURCE[1], one_interval_matrix_sha256=control.SOURCE[1],
        two_interval_runs=runs,outcomes=outcomes,paired_hold_ticks=pairs,common_hold_ticks=matrix.common_samples(all_runs),
        scope="Idealized immediate adoption of an offline fitted mass after the second completed command. Each replay reproduces both fit inputs before the adopted mass influences torque. Synthetic trajectory, sampled clearance, no estimator timing or hardware qualification."))


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
