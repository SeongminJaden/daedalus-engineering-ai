import json
import math
import os
from pathlib import Path
import pytest


def test_counterfactual_is_carried_and_never_authorized():
    from projects.manipulator import embodiment_heavy_second_return as study
    path=os.environ.get("SECOND_RETURN_ARCHIVE")
    report=json.loads(Path(path).read_bytes()) if path else study.audit()
    p=report["protocol"]
    fresh=study.io.pinned(study.FRESH)
    assert report["protocol_sha256"]==study.io.digest(p)
    assert p["start"]==study.control.state(fresh["result"]["run"]["trace"][-1])
    assert study.io.digest(p["start"])!=p["registered_start_sha256"]
    assert report["operational_status"]=="withheld_prefix_rms" and report["successor"] is None
    rows=report["run"]["trace"]
    assert study.control.state(rows[0])==p["start"] and rows[-1]["tick"]==8
    rms2=sum(row["command"]["applied_nm"][1]**2 for row in rows[:-1])/8
    expected=math.sqrt((fresh["duty"]["prefix_shoulder_rms_nm"]**2*8+.25*rms2)/8.25)
    assert expected==pytest.approx(report["conditional_duty"]["prefix_rms_nm"])


def test_missing_return_target_tamper_refused():
    from projects.manipulator import embodiment_heavy_second_return as s
    args=list(map(s.io.pinned,(s.FRESH,s.relay.PARENT,s.control.prior.RESET,s.control.BUDGET,s.control.RELAY)))
    heavy=next(row for row in args[3]["rows"] if row["identity"]==args[1]["protocol"]["identity"])
    heavy["reports"]["4_visits_3.50Nm"]["missing_returns"][1]["to_state"]="other"
    with pytest.raises(ValueError,match="source or registered duration"):
        s.lineage(*args)
