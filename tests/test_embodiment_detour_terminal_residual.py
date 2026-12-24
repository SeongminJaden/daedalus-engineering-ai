import hashlib
import json
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_detour_terminal_residual as study

ARCHIVE=study.SOURCE_PATH.with_name("embodiment-detour-terminal-residual-v1.json")


def test_archive_reproduces_and_vectors_close():
    result=study.audit()
    raw=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert raw==ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="07f1fb21cee9947d29236799b3a10ef7d05c652379b9cb947a99f55f9a5ec6b0"
    for s in result["window"]:
        comps=list(s["components"].values())
        np.testing.assert_allclose(np.sum([c["xyz_m"] for c in comps],axis=0),s["total_xyz_m"],atol=1e-15)
        assert sum(c["projected_m"] for c in comps)==pytest.approx(s["goal_error_m"],abs=1e-14)
    assert [s["tick"] for s in result["window"] if s["control"] is not None]==list(range(76,80))
    assert result["window"][-1]["components"]["reference_minus_endpoint"]["norm_m"]==0


def test_independent_fk_directional_derivative():
    input_report=json.loads(study.SOURCE_PATH.read_bytes())
    saved=input_report["rows"][0]["run"]["trace"][-1]
    q,v=np.array(saved["q_rad"]),np.array(saved["qd_rad_s"])
    goal=np.array(input_report["rows"][0]["goal_m"])
    stock=study.previous.parent.prior.ticks.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    dt=1e-5
    plus=forward_kinematics(arm,q+dt*v).tool_position()
    minus=forward_kinematics(arm,q-dt*v).tool_position()
    s=json.loads(ARCHIVE.read_bytes())["window"][-1]
    np.testing.assert_allclose((plus-minus)/(2*dt),s["tcp_velocity_m_s"],atol=1e-10)
    derivative=(np.linalg.norm(plus-goal)-np.linalg.norm(minus-goal))/(2*dt)
    assert derivative==pytest.approx(s["instantaneous_error_rate_m_s"],abs=1e-10)
