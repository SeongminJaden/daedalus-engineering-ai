import pytest
from projects.manipulator.embodiment_pilot import pilot_rows


def test_frozen_pairs_and_length_only_effect():
    rows = list(pilot_rows())
    assert rows == list(pilot_rows((.02,0)))
    assert len(rows)==len({r["row_id"] for r in rows})==10
    assert len({r["pair_id"] for r in rows})==5
    for base,changed in zip(rows[::2],rows[1::2]):
        for key in ("pair_id","time_s","q_rad","trajectory_sha256","reference_target_m"):
            assert base[key]==changed[key]
        assert base["design_sha256"]!=changed["design_sha256"]
        assert base["failure_reason"] is None and changed["failure_reason"]=="position_tolerance_exceeded"
        assert base["success"] and base["position_error_m"]==0
        assert not changed["success"] and changed["position_error_m"]==pytest.approx(.02)
    assert rows[0]["static_holding_torque_nm"] != rows[1]["static_holding_torque_nm"]
    assert all(r["success"] for r in pilot_rows(tolerance=.021))


@pytest.mark.parametrize("changes",[(0.,),(0.,0.),(.01,.02),(0.,-1.)])
def test_invalid_geometry(changes):
    with pytest.raises(ValueError):
        list(pilot_rows(changes))
