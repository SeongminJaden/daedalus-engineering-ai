import hashlib

import numpy as np
import pytest

from projects.manipulator import embodiment_key_tray_payload_retime as study


def test_old_and_revised_deadlines_and_analytic_reference():
    report = study.audit()
    assert report["original_deadline_s"]==3.125 and report["revised_deadline_s"]==3.5
    for wall,c in report["cases"].items():
        name,sha = report["controls"][wall]
        record = study.data.dataset.pinned(study.data.dataset.ROOT/name,sha)
        q0 = np.array(record["release"]["reference_q_rad"])
        q1 = np.array(record["legs"][0]["ik"]["retarget_q_rad"])
        trace = c["trace"]
        assert len(trace)==33 and c["old_deadline_error_m"]==trace[20]["error_m"]
        assert c["retimed"]["error_m"]==trace[-1]["error_m"] and c["retimed"]["trace_sha256"]==study.data.digest(trace)
        for row in trace:
            u=row["tick"]/32
            np.testing.assert_allclose(row["reference_q_rad"],q0+(q1-q0)*(10*u**3-15*u**4+6*u**5),atol=1e-12,rtol=0)
        clips=sum(bool(r["command"]["clipped_joints"]) for r in trace if r["command"])
        assert clips==c["retimed"]["clipped_ticks"]
        assert not c["control_225g"]["passed"] and c["control_200g"]["passed"]
    assert hashlib.sha256(study.data.dataset.prior.encoded(report).encode()).hexdigest()==REPORT_SHA


def test_reject_changed_endpoint_identity():
    pin=study.data.dataset.pinned
    root=study.data.dataset.ROOT
    parent=pin(root/study.SOURCE[0],study.SOURCE[1])
    name,sha=parent["sources"]["4.1"]
    record=pin(root/name,sha)
    old=parent["cases"]["4.1"]
    old["ik_sha256"]="changed"
    with pytest.raises(ValueError,match="Mismatch"):
        study.bind(record,old)


REPORT_SHA = "5c0c69eed1525e0636a449e64e04c0dcb1e475b3a8626f75d25ca57e5b1b3c8f"
