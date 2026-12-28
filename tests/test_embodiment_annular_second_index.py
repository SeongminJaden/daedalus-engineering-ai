from copy import deepcopy

import pytest

from projects.manipulator import embodiment_annular_second_index as study


def sources():
    arm = "125.462_mm"
    old = study.io.read(study.io.ROOT,*study.returning.ARC)["cases"][arm]
    ret = study.io.read(study.io.ROOT,*study.duty.RETURN)["cases"][arm]
    return old,ret


def test_return_continuation_uses_achieved_velocity_and_rejects_transplant():
    first,ret = sources()
    s = study.continued_start(first,ret,ret["design"])
    assert s == study.duty.state(ret["run"]["trace"][-1])
    assert s["qd_rad_s"] != first["start"]["qd_rad_s"]
    ret["start"]["qd_rad_s"] = [0.]*6
    with pytest.raises(ValueError):
        study.continued_start(first,ret,ret["design"])


def test_changed_reference_rejected_and_failed_leg_blocks_successors():
    first,ret = sources()
    first_leg = first["segments"][0]["run"]
    def wrong(*args):
        return dict(first_leg,source_reference_sha256="different")
    with pytest.raises(ValueError,match="reference"):
        study.replay(first["start"],first,{},0,wrong)
    def fail(*args):
        r = deepcopy(first_leg)
        r["checks"]["unclipped"] = False
        return r
    caps = dict(mass_kg=2,requested_torque_nm=4,stress_pa=100000)
    rows,end = study.replay(first["start"],first,caps,ret["design"]["mass_kg"],fail)
    assert end is None and [r["status"] for r in rows] == ["failed"]+["blocked_predecessor"]*3
    assert all(r["run"] is None for r in rows[1:])
