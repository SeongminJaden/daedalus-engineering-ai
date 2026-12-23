from copy import deepcopy
import numpy as np
import pytest
from projects.manipulator import embodiment_independent_point_design as m


def test_geometry_mass_and_archived_torques_on_shared_targets():
    report = m.study()
    assert len(report["shared_reachable_target_ids"]) == 3
    short, nominal = report["cases"]
    assert report["nondominated_designs"] == [short["design_sha256"]]
    assert short["reached_count"] == nominal["reached_count"] == 3
    assert nominal["forearm_length_m"]-short["forearm_length_m"] == pytest.approx(.02)
    assert nominal["modeled_link_mass_kg"]-short["modeled_link_mass_kg"] == pytest.approx(nominal["forearm_mass_kg"]-short["forearm_mass_kg"])
    for c in (short,nominal):
        failed, = [r for r in c["rows"] if r["static_hold_nm"] is None]
        assert failed["position_status"] == "outside_reach_bound" and failed["q_rad"] is None
        expected = np.max(np.abs([r["static_hold_nm"] for r in c["rows"] if r["static_hold_nm"]]),axis=0)
        np.testing.assert_allclose(c["peak_abs_hold_nm"],expected)


def test_wrong_design_or_torque_rejected(monkeypatch):
    original = m.prior.load(*m.SOURCE)
    for key in ("design","torque"):
        changed = deepcopy(original)
        r = changed["rows"][0]
        if key == "design":
            r["design_sha256"] = "wrong"
        else:
            r["direct_ik"]["static_holding_torque_nm"][1] += .01
        monkeypatch.setattr(m.prior,"load",lambda *args:changed)
        with pytest.raises(ValueError,match="mismatch"):
            m.study()
