import json
from pathlib import Path

import numpy as np

from projects.manipulator import embodiment_behavior_clone_detour_wall_exact as study


def test_six_cells_exact_compensation_and_actual_gravity():
    archive = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-wall-exact-v1.json").read_text())
    matrix = study.control.matrix
    out = matrix.replay.wall.adoption.lut.timing.delayed.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    access = out.leg.hold.access
    geometry = next(g for g in matrix.load(*out.plant.SOURCE)["candidates"] if g["dimensions_mm"] == [70,100,1.4])
    arm = access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2], geometry["dimensions_mm"])
    assert set(archive["exact_runs"]) == {"thin","nominal","thick"}
    assert archive["estimate_outcomes"] == matrix.load(*study.control.SOURCE)["outcomes"]
    assert len(archive["common_ticks"]) == min(v["stopping_tick"] for name in ("exact_outcomes","estimate_outcomes") for v in archive[name].values())
    for case, run in archive["exact_runs"].items():
        assert [c["controller_payload_kg"] for c in run["commands"]] == [.25]*2 + [.275]*23
        q = np.array(run["hold"]["initial_state"]["q_rad"])
        command = run["hold"]["commands"][0]
        _, gravity, _ = out.plant.plant_terms(arm,q,np.zeros_like(q),geometry["cases"][case],.275)
        np.testing.assert_allclose(command["channel_residual_nm"], (command["applied_nm"] - gravity)[1:3])
        for i, tick in enumerate(archive["common_ticks"]):
            for label in ("exact","estimated"):
                assert tick[f"{case}_{label}"] == archive["paired_ticks"][case][i][label]
