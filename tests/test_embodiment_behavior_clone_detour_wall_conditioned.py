from pathlib import Path
import json
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_wall_conditioned as model


def test_section_lineage_inputs_and_adoption():
    rows = json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-wall-conditioned-v1.json").read_text())["rows"]
    matrix = model.fit.matrix
    previous = matrix.load(*model.SOURCE)
    fits = matrix.load(*model.replay.SOURCE)["rows"]
    from projects.manipulator.embodiment_behavior_clone import _digest
    for case,row in rows.items():
        source = fits[case]
        assert row["section_properties_sha256"] == source["physical_properties_sha256"]
        assert row["observations_and_commands_sha256"] == _digest([source["applied_nm"],source["observations_rad"]])
        prior = previous["two_interval_runs"][case]
        assert row["error_g"] == pytest.approx(1000*(row["conditioned_kg"]-.275))
        if case=="nominal":
            assert row["grid_sha256"] == source["grid_sha256"]
            assert row["outcome"] == previous["outcomes"][case]["two"]
        else:
            assert row["new_run"]["rigid_properties_sha256"] == prior["rigid_properties_sha256"]
            model.replay.verify(row["new_run"],prior,dict(source,two_interval_kg=row["conditioned_kg"]))
            assert row["common_hold_ticks"][23]["conditioned"]["position_error_m"] == row["new_run"]["hold"]["poses"][24]["position_error_m"]
