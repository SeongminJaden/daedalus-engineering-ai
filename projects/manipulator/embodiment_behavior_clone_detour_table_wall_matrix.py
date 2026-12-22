"""Compare three physical sections under one nominal controller at common hold ticks."""
import json
from . import embodiment_behavior_clone_detour_table_wall_replay as replay
from .embodiment_behavior_clone import seal
from .embodiment_transfer_fixture import load

THIN = ("embodiment-behavior-clone-detour-table-wall-replay-v1.json",
        "d052b03373fae408a50f0e15500d777213a7637e4b9187223dc1e13811cc02ce")


def common_samples(runs):
    ticks = min(len(run["hold"]["commands"]) for run in runs.values())
    rows = []
    for tick in range(1, ticks + 1):
        row = {"completed_hold_updates": tick}
        for case, run in runs.items():
            pose = run["hold"]["poses"][tick]
            command = run["hold"]["commands"][tick - 1]
            if pose["tick"] != tick or command["tick"] != tick - 1:
                raise ValueError("Unmatched hold clocks")
            row[case] = dict(position_error_m=pose["position_error_m"],
                             tcp_speed_m_s=pose["tcp_speed_m_s"],
                             prior_command_gravity_residual_nm=command["channel_residual_nm"])
        rows.append(row)
    return rows


def study():
    thick = replay.run_case("thick")
    thin = load(*THIN)
    nominal = load(*replay.wall.SOURCE)["deterministic_evidence"]
    if (thin["nominal_replay_sha256"] != replay.wall.SOURCE[1]
            or thin["controller_rigid_properties_sha256"] != thick["controller_rigid_properties_sha256"]
            or thin["table_sha256"] != thick["table_sha256"]):
        raise ValueError("Unmatched nominal controller or table")
    runs = {k: v["run"] for k, v in (("thin", thin), ("nominal", nominal), ("thick", thick))}
    return seal(dict(schema="daedalus.bc_detour_table_wall_matrix.v1",
                     thin_archive_sha256=THIN[1], nominal_archive_sha256=replay.wall.SOURCE[1],
                     thick=thick, common_hold_samples=common_samples(runs),
                     outcomes=dict(thin=thin["comparison"]["endpoint"],
                                   nominal=thick["comparison"]["nominal"],
                                   thick=thick["comparison"]["endpoint"]),
                     scope="First interval uses the same applied torque; subsequent closed-loop trajectories and estimates depend on the actual section. "
                           "Hold residual is applied command minus actual modeled gravity at command start. Common rows end at earliest termination."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
