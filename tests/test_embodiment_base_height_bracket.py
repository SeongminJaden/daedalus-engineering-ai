from pathlib import Path
import json
import pytest
pytest.importorskip("build123d")
from projects.manipulator import embodiment_base_height_bracket as m


def test_regenerated_bracket_and_witnesses():
    result=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-base-height-bracket-v1.json"
    assert result==json.loads(path.read_text())
    b=result["bracket"]
    trials={r["height_mm"]:r for r in result["trials"]}
    assert all(r["checked"]==80 for r in trials.values())
    assert 0<b["width_mm"]<=.25
    assert trials[b["observed_failure_mm"]]["minimum"]["distance_mm"]<1
    assert trials[b["observed_pass_mm"]]["passed"]==80
    assert trials[b["observed_pass_mm"]]["minimum"]["distance_mm"]>=1


def test_no_passing_anchor_and_invalid_requirement():
    assert m.study(4.)["bracket"] is None
    with pytest.raises(ValueError):
        m.study(float("nan"))
