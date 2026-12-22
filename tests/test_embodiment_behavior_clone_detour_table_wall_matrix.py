import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_detour_table_wall_matrix as study


def test_thick_replay_and_common_hold_clocks():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-table-wall-matrix-v1.json"
    archive = json.loads(path.read_text())
    thick = archive["thick"]
    thin = study.load(*study.THIN)
    nominal = study.load(*study.replay.wall.SOURCE)["deterministic_evidence"]
    runs = {case: src["run"] for case, src in (("thin", thin), ("thick", thick), ("nominal", nominal))}
    assert study.common_samples(runs) == archive["common_hold_samples"]
    assert len(archive["common_hold_samples"]) == min(r["stopping_tick"] for r in archive["outcomes"].values())
    registered = study.load(*study.replay.SOURCE)["cases"]["thick"]
    assert thick["physical_rigid_properties_sha256"] == registered["physical_properties_sha256"]
    run = runs["thick"]
    assert run["motion"]["control_tick_q_rad"][1] == registered["q1_rad"]
    assert [r["controller_payload_kg"] for r in run["commands"]] == [.25] * 2 + [registered["lookup"]["estimate_kg"]] * 23
    out = study.replay.wall.adoption.lut.timing.delayed.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    geometry = next(g for g in study.load(*out.plant.SOURCE)["candidates"] if g["section_design_sha256"] == run["section_sha256"])
    access = out.leg.hold.access
    arm = access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2], geometry["dimensions_mm"])
    pose = np.array(run["hold"]["initial_state"]["q_rad"])
    command = run["hold"]["commands"][0]
    _, gravity, _ = out.plant.plant_terms(arm, pose, np.zeros_like(pose), geometry["cases"]["thick"], .275)
    np.testing.assert_allclose(command["channel_residual_nm"], (command["applied_nm"] - gravity)[1:3])
    run["hold"]["poses"][1]["tick"] += 1
    with pytest.raises(ValueError, match="clocks"):
        study.common_samples(runs)
