import json
from pathlib import Path
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_wall_two_replay as model


def test_pre_adoption_evidence_and_synchronized_comparisons():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-wall-two-replay-v1.json"
    data = json.loads(path.read_text())
    rows = model.fit.matrix.load(*model.SOURCE)["rows"]
    exact = model.fit.matrix.load(*model.fit.swap.SOURCE)
    horizon = min(r["stopping_tick"] for outcomes in data["outcomes"].values() for r in outcomes.values())
    assert len(data["common_hold_ticks"]) == horizon
    for case,run in data["two_interval_runs"].items():
        ref = exact["exact_runs"][case]
        model.verify(run,ref,rows[case])
        assert run["payload_kg"] == .275
        assert len(run["commands"]) == 25
        assert data["outcomes"][case]["exact"] == exact["exact_outcomes"][case]
        assert data["outcomes"][case]["one"] == exact["estimate_outcomes"][case]
        assert data["common_hold_ticks"][-1][case+"_two"]["tcp_speed_m_s"] == run["hold"]["poses"][horizon]["tcp_speed_m_s"]
        with pytest.raises(ValueError):
            model.verify(run,ref,dict(rows[case],two_interval_kg=.25))
