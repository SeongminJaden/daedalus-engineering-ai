import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_frame_selected_sequence as study


@pytest.fixture(scope="module")
def doc():
    p=os.environ.get("FRAME_SELECTED_SEQUENCE_REPORT")
    return json.loads(Path(p).read_text()) if p else study.audit()


def test_requery_starts_and_no_control_substitution(doc):
    for method in ("hull","radial"):
        state=doc["initial"]
        for i,leg in enumerate(doc["legs"]):
            decision=leg["decisions"][method]
            if state is None:
                assert decision["status"]=="blocked_predecessor" and decision["execution"] is None
            if decision["execution"]:
                w=leg["runs"][decision["execution"]]
                assert w["start"]==state
                if w["run"]:
                    assert study.io.digest(w["run"]["trace"])==w["run"]["trace_sha256"]
                    assert (w["run"]["trace_sha256"]==leg["matched_control"]["trace_sha256"])==(i==0)
                    assert (study.io.digest(state)==leg["matched_start_sha256"])==(i==0)
                state=w["end"]
            else:
                state=None
        assert doc["completed"][method]==(state is not None)


def test_gate_failure_prevents_handoff(doc):
    w=next(iter(doc["legs"][0]["runs"].values()))
    r=w["run"]
    checks,end=study.handoff(r,w["start"],doc["design"],dict(doc["caps"],requested_torque_nm=0))
    assert checks["torque_budget"] is False and end is None
    with pytest.raises(ValueError,match="state"):
        study.handoff(r,dict(w["start"],reference_q_rad=[0.]*6),doc["design"],doc["caps"])
