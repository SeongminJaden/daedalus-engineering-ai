import json
import numpy as np
import pytest
from projects.manipulator import embodiment_bayonet_wall_achieved_contact as study


def test_regeneration():
    raw=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert raw.encode()==study.ARCHIVE.read_bytes()


def test_tampered_or_blocked_release():
    d=json.loads(study.handoff.ARCHIVE.read_bytes())
    d["handoff"]["state"]["qd_rad_s"]=[0.]*6
    with pytest.raises(ValueError):
        study.state_from(d)
    d["status"]="failed_movement"
    assert study.state_from(d) is None


def test_common_start_force_and_request_specific_gates():
    d=json.loads(study.ARCHIVE.read_bytes())
    prefix=study.source.radial.previous.pinned(study.handoff.ARCHIVE,study.SHA)
    state=study.state_from(prefix)
    protocol=study.source.radial.previous.pinned(study.handoff.transfer.choice.parent.control.ARCHIVE,d["protocol_sha256"])
    assert d["state_sha256"]==study.source.digest(state)
    assert {k:r["request_n"] for k,r in d["cases"].items()}=={"nominal":.75,"overload":2.}
    for case in d["cases"].values():
        r=case["run"]
        trace=r["trace"]
        assert trace[0]["q_rad"]==state["q_rad"] and trace[0]["qd_rad_s"]==state["qd_rad_s"]
        assert trace[0]["depth_m"]==prefix["hold"]["fixture"]["depth_m"][-1]
        np.testing.assert_allclose([x["force_n"] for x in trace],
                                   [protocol["stiffness_n_m"]*max(0.,x["depth_m"]) for x in trace],rtol=0,atol=0)
        complete=len(trace)==301 and r["status"]=="completed"
        safe=complete and not r["tripped"] and r["peak_sampled_force_n"]<=protocol["contact_limit_n"]
        raw=safe and max(abs(x["force_n"]-case["request_n"]) for x in trace[-51:])<=protocol["tracking_tolerance_n"]
        assert raw==r["raw_pass"] and study.source.digest(trace)==r["trace_sha256"]
        assert case["decision"]["raw_eligible"]==(raw and all(case["decision"]["physical"].values()))
