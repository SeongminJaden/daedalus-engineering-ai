"""Hold the adopted compensation at the nominal estimate across physical wall cases."""
import json
from concurrent.futures import ProcessPoolExecutor
from . import embodiment_behavior_clone_detour_table_wall_matrix as matrix

SOURCE = ("embodiment-behavior-clone-detour-table-wall-matrix-v1.json",
          "5b6ac8b6e9b7bf70efb52490e0545c80fd6e023680d8165875999d59595f04ab")


def endpoint(args):
    case, mass = args
    lineage = matrix.replay.wall.adoption.lut.timing.delayed.immediate.estimator.history.prior.matrix
    run, _, _ = lineage.reset.matched.run(zero_integral=True, controller_payload_kg=.25,
        first_interval_fit=lambda *_: mass, fit_delay_ticks=1, plant_wall_case=case)
    return run, lineage.metrics(run["motion"], run["hold"])


def study():
    archived = matrix.load(*SOURCE)
    thin = matrix.load(*matrix.THIN)
    nominal = matrix.load(*matrix.replay.wall.SOURCE)["deterministic_evidence"]["run"]
    prior = {"thin": thin["run"], "thick": archived["thick"]["run"]}
    mass = nominal["commands"][2]["controller_payload_kg"]
    controls = {"nominal": nominal}
    outcomes = {"nominal": archived["outcomes"]["nominal"]}
    with ProcessPoolExecutor(max_workers=2) as pool:
        for case, (run, metrics) in zip(prior, pool.map(endpoint, [(case, mass) for case in prior])):
            if (run["commands"][:2] != prior[case]["commands"][:2]
                    or run["motion"]["control_tick_q_rad"][:3] != prior[case]["motion"]["control_tick_q_rad"][:3]
                    or run["initial_state"] != nominal["initial_state"]
                    or run["command_reference_sha256"] != nominal["command_reference_sha256"]):
                raise ValueError("Unmatched pre-adoption control")
            controls[case], outcomes[case] = run, metrics
    return matrix.seal(dict(schema="daedalus.bc_detour_wall_control.v1", source_sha256=SOURCE[1],
        thin_sha256=matrix.THIN[1], nominal_sha256=matrix.replay.wall.SOURCE[1],
        fixed_compensation_from_command_three_kg=mass, first_two_commands_kg=.25, actual_payload_kg=.275,
        fixed_outcomes=outcomes, estimated_outcomes=archived["outcomes"],
        fixed_common_ticks=matrix.common_samples(controls),
        paired_ticks={c: matrix.common_samples({"fixed": controls[c], "estimated": prior[c]}) for c in prior},
        controls={c: controls[c] for c in prior}, scope="Fixed nominal lookup result preserves nominal replay. Across walls physical mass, center and inertia tensor vary together, including gravity. Within each wall only adopted compensation changes."))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
