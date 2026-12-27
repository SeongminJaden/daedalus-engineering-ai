import json
import math
import os
from pathlib import Path
import pytest


@pytest.fixture(scope="module")
def report():
    from projects.manipulator import embodiment_heavy_second_return_retime as trial
    path=os.environ.get("SECOND_RETIME_ARCHIVE")
    return json.loads(Path(path).read_bytes()) if path else trial.audit()


def test_same_endpoint_reference_and_conditional_only(report):
    from projects.manipulator import embodiment_heavy_second_return_retime as t
    old=t.io.pinned(t.SOURCE)
    p=report["protocol"]
    for k in ("start","target","identity","payload_kg","caps","limits","peak_cap_nm"):
        assert p[k]==old["protocol"][k]
    assert p["ticks"]==48
    assert t.io.digest(p)==report["protocol_sha256"]
    trace=report["run"]["trace"]
    assert t.prior.control.state(trace[0])==p["start"]
    for a,b in zip(old["run"]["trace"],trace[::6],strict=True):
        assert a["reference_q_rad"]==pytest.approx(b["reference_q_rad"],abs=1e-13)
    assert report["old_deadline_error_m"]==trace[8]["error_m"]
    assert report["operational_status"]=="withheld_prefix_rms" and report["successor"] is None


def test_updated_rms_and_time(report):
    from projects.manipulator import embodiment_heavy_second_return_retime as t
    f=t.io.pinned(t.prior.FRESH)["duty"]
    tau=[r["command"]["applied_nm"][1] for r in report["run"]["trace"][:-1]]
    spent=f["prefix_s"]*f["prefix_shoulder_rms_nm"]**2+math.fsum(v*v for v in tau)/32
    c=report["conditional_duty"]
    assert c["prefix_s"]==9.5 and c["remaining_s"]==4.25
    assert c["prefix_rms_nm"]==pytest.approx(math.sqrt(spent/9.5))
    assert c["remaining_integral_nm2_s"]==pytest.approx(13.75*3.5**2-spent)
