from pathlib import Path
import json
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_wall_uncertainty as model
from projects.manipulator.embodiment_behavior_clone import _digest


def test_wall_inputs_and_paired_replays():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-wall-uncertainty-v1.json"
    artifact = json.loads(path.read_text())
    matched = model.fit.matrix.load(*model.SOURCE)["rows"]
    for case, results in artifact["cases"].items():
        controls = matched[case]
        assert results["fit_inputs_sha256"] == controls["observations_and_commands_sha256"]
        assert results["physical_properties_sha256"] == controls["section_properties_sha256"]
        rows = results["rows"]
        assert [r["wall_error_mm"] for r in rows] == [-.1,0.,.1]
        assert rows[1]["outcome"] == controls["outcome"]
        masses = []
        for row in rows:
            assert row["assumed_wall_mm"] == pytest.approx(results["physical_wall_mm"]+row["wall_error_mm"])
            props = row["estimator_rigid_properties"]
            assert row["rigid_properties_sha256"] == _digest(props)
            masses.append(props["mass_kg"])
            if row["new_run"]:
                run = row["new_run"]
                assert run["commands"][:2] == controls["new_run"]["commands"][:2]
                assert row["replay_sha256"] == _digest(run)
                assert run["payload_kg"] == .275
        assert masses[0] < masses[1] < masses[2]
