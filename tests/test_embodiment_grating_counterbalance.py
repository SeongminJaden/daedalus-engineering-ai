import math
import pytest
from projects.manipulator import embodiment_grating_counterbalance as study


def test_work_sign_and_opposite_anchor():
    for q in [-.07,.023]:
        s = study.SPRING
        eps = 1e-6
        r = study.at_angle(q,s)
        minus_derivative = (study.at_angle(q-eps,s)["energy_j"]-study.at_angle(q+eps,s)["energy_j"])/(2*eps)
        assert math.isclose(r["assist_nm"],minus_derivative,rel_tol=1e-8)
        assert study.at_angle(-q,dict(s,anchor_xy_m=[0,-.05]))["assist_nm"] == pytest.approx(-r["assist_nm"])
    slack = study.at_angle(0,dict(study.SPRING,free_pin_length_m=.1))
    assert slack["assist_nm"] == slack["tension_n"] == slack["energy_j"] == 0


def test_registered_holds_and_mass_uncertainty():
    d = study.audit()
    control = study.drive.io.read(study.drive.io.choice.ROOT,study.SOURCE)
    assert len(d["holds"]) == 4 and d["qualified"] is None and d["installed_mass_kg"] is None
    for h,c in zip(d["holds"],control["holds"],strict=True):
        assert h["donor"] == c["donor"] and h["stage"] == c["stage"]
        assert h["residual_shoulder_nm"] == pytest.approx(c["shoulder_nm"]-h["spring"]["assist_nm"])
        assert h["conditional_margin_with_added_mass_nm"] < h["torque_margin_nm"]
        assert h["hold_torque_pass"] == (h["peak_actuator_nm"] <= control["registered_caps"]["requested_torque_nm"])
    assert d["allowance_after_active_wire_estimate_kg"] < d["total_added_mass_allowance_kg"]
