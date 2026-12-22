"""Known-payload diagnostic on all three plants, paired with frozen table estimates."""
import json
from concurrent.futures import ProcessPoolExecutor

from . import embodiment_behavior_clone_detour_wall_control as control

MASS_KG = .275


def study():
    matrix = control.matrix
    baseline = matrix.load(*control.SOURCE)
    estimates = {"thin": matrix.load(*matrix.THIN)["run"],
                 "nominal": matrix.load(*matrix.replay.wall.SOURCE)["deterministic_evidence"]["run"],
                 "thick": baseline["thick"]["run"]}
    runs, outcomes, pairs = {}, {}, {}
    with ProcessPoolExecutor(max_workers=2) as pool:
        for case, (run, metrics) in zip(estimates, pool.map(control.endpoint, [(c, MASS_KG) for c in estimates])):
            estimated = estimates[case]
            if (run["commands"][:2] != estimated["commands"][:2]
                    or run["commands"][2]["update_state"] != estimated["commands"][2]["update_state"]
                    or run["payload_kg"] != MASS_KG or run["command_reference_sha256"] != estimated["command_reference_sha256"]):
                raise ValueError("Comparisons require identical physical payload, reference and adoption state")
            runs[case], outcomes[case] = run, metrics
            pairs[case] = matrix.common_samples({"exact": run, "estimated": estimated})
    six = {f"{c}_{label}": run for label, cases in (("exact", runs), ("estimated", estimates)) for c, run in cases.items()}
    return matrix.seal(dict(schema="daedalus.bc_detour_wall_exact.v1", table_matrix_sha256=control.SOURCE[1],
        thin_archive_sha256=matrix.THIN[1], nominal_archive_sha256=matrix.replay.wall.SOURCE[1],
        actual_payload_kg=MASS_KG, fixed_from_command_three_kg=MASS_KG, exact_runs=runs, exact_outcomes=outcomes,
        estimate_outcomes=baseline["outcomes"], common_ticks=matrix.common_samples(six), paired_ticks=pairs,
        scope="Known-load simulation diagnostic. Each pair retains its actual plant and actual-gravity residual scoring, nominal controller, first two 250 g commands and common adoption state."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
