import hashlib
import json
import numpy as np
import pytest
from core.assembly import forward_kinematics,gravity_vector,joint_torques
from projects.manipulator import embodiment_detour_independent_sites as study


@pytest.fixture(scope="module")
def result():
    return study.audit()


def test_source_identity_and_deterministic_output(result):
    raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()=="4db9b4012b36316735d37abaa0443c574dcd95af4724724028337af0263b9c98"
    nominal,short=result["designs"]
    assert nominal["seed_q_rad"]==short["seed_q_rad"]
    assert [r["target_id"] for r in nominal["rows"]]==[r["target_id"] for r in short["rows"]]
    assert len(set(r["target_id"] for r in short["rows"]))==4
    assert nominal["design_sha256"]!=short["design_sha256"]


def test_unreachable_null_and_failing_stock(result):
    for d in result["designs"]:
        reached=[r for r in d["rows"] if r["position_status"]=="reached"]
        assert len(reached)==3
        for r in reached:
            assert all(r["checks"][k] for k in ("holding","stress","displacement"))
            assert len(r["stock"])==10 and not r["passes"]
            assert [(p["pair"],p["status"]) for p in r["stock"] if p["status"]!="positive_gap"]==[
                (["base_column","forearm"],"positive_material_overlap")]
        neg,=[r for r in d["rows"] if r["position_status"]=="outside_reach_bound"]
        assert neg["iterations"]==0 and neg["static"] is neg["stock"] is neg["checks"] is None


def test_fk_and_loaded_gravity(result):
    short,*_=study.short.sources()
    for arm,d in zip((study.short.loaded.assembly(),short),result["designs"],strict=True):
        for r in d["rows"][:3]:
            q=r["solver_q_rad"]
            assert np.linalg.norm(forward_kinematics(arm,q).tool_position()-r["goal_m"])==pytest.approx(r["position_error_m"],abs=1e-13)
            tau=joint_torques(arm,q,2700.,tip_force_n=.125*gravity_vector())
            np.testing.assert_allclose(tau,r["static"]["holding_nm"],atol=1e-10)
