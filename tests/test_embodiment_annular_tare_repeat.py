import math

import pytest

from projects.manipulator import embodiment_annular_tare_repeat as study


def test_rms_uses_every_interval_once_with_applied_torque():
    def run(ts):
        return {"trace":[{"command":{"applied_nm":[t]*6}} for t in ts]+[{"command":None}]}
    assert study.rms([run([1]),run([-3,-3,-3])])==pytest.approx([math.sqrt(7)]*6)


def test_failed_return_stops_without_reading_missing_trace():
    assert study.return_end({"status":"failed"}, {}, None,None) is None


def test_second_index_receives_own_return_velocity_and_reference():
    old=study.io.read(study.io.ROOT,*study.SOURCE)
    idx=study.io.read(study.io.ROOT,*study.returning.SOURCE)
    key=old["estimates_nm"][0]
    r=old["cases"][key]
    case=idx["cases"][key]
    args=(case["terminal"],case["suffix"][-1]["run"]["trace_sha256"],old["reference_sha256"])
    end=study.return_end(r,*args)
    assert end==study.returning.accounting.state(r["run"]["trace"][-1])
    r["terminal"]["qd_rad_s"]=[0.]*6
    with pytest.raises(ValueError,match="terminal"):
        study.return_end(r,*args)
