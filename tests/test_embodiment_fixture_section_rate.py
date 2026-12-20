import json
import pytest
from projects.manipulator import embodiment_fixture_section_rate as s


def test_opposing_vectors_cancel_without_adding_norms():
    def row(t,x):
        return dict(tick=t,time_s=t/192,rigid_residual_base_m=[x,0.,0.],
                    **{m:dict(structural_base_m=[-x,0.,0.]) for m in s.MODES})
    d=s.interval(row(384,0.),row(388,.001))
    assert d["rigid_interval_speed_m_s"]==.048
    assert d[s.MODES[0]]["combined_interval_speed_m_s"]==0
    with pytest.raises(ValueError):
        s.interval(row(384,0.),row(392,0.))


def test_reproducible_95_intervals_without_terminal_extrapolation():
    d=s.study()
    assert d==json.loads((s.ref.ROOT/"embodiment-fixture-section-rate-v1.json").read_bytes())
    assert len(d["intervals"])==95
    assert d["intervals"][0]["start_s"]==2.
    assert d["intervals"][-1]["end_s"]==191/48
    assert any(r["rigid_interval_speed_m_s"]!=r["end_rigid_instantaneous_speed_m_s"] for r in d["intervals"])
