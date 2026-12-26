import hashlib
import math

import pytest

from projects.manipulator import embodiment_key_tray_midwall_payload as study


def test_reject_different_issued_goal():
    root=study.prior.data.dataset.ROOT
    parent=study.prior.data.dataset.pinned(root/study.PARENT[0],study.PARENT[1])
    parent["cases"]["4.1"]["action"]["command_m"]=[0,0,0]
    with pytest.raises(ValueError, match="issued"):
        study.common_command(parent["cases"])


def test_design_release_and_verdict():
    result=study.audit()
    assert result["status"]=="failed"
    assert result["phases"]["movement"]["metrics"]["passed"] and result["phases"]["hold"]["metrics"]["passed"]
    assert set(k for k,v in result["mark"]["metrics"]["checks"].items() if not v)=={"peak_stress","peak_request","unclipped"}
    assert result["mass_pass"]
    props=result["geometry"]["beam"]
    t=4.05/1000
    area=.04*.08-(.04-2*t)*(.08-2*t)
    assert math.isclose(area*props["length_m"]*2700,props["mass_kg"])
    assert result["geometry"]["design_sha256"] not in {r["design_sha256"] for r in result["controls"].values()}
    assert result["release_sha256"] not in {r["release_sha256"] for r in result["controls"].values()}
    if result["mark"]:
        trace=result["mark"]["trace"]
        for k in ("q_rad","qd_rad_s","reference_q_rad"):
            assert trace[0][k]==result["release"][k]
        assert len(trace)==33
        assert result["release_sha256"]==study.prior.data.digest(result["release"])
        assert result["mark"]["metrics"]["clipped_ticks"]==sum(bool(r["command"]["clipped_joints"]) for r in trace if r["command"])
    assert hashlib.sha256(study.prior.data.dataset.prior.encoded(result).encode()).hexdigest()==REPORT_SHA


REPORT_SHA = "6b7e68c3abc8aaa8d55a2c08e3ec0711e20c28746555044a7d0ebb1337e2f72b"
