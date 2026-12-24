import json
import numpy as np
import pytest
from core.assembly import forward_kinematics,gravity_vector,joint_torques
from projects.manipulator import embodiment_detour_site_postures as study


def test_exact_regeneration_and_seeds():
    report=study.audit()
    assert json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n"==study.ARCHIVE.read_text()
    assert len(report["designs"])==2
    for d in report["designs"]:
        seed=d["seed_q_rad"].copy()
        seed[2]=-seed[2]
        assert seed==d["alternate_seed_q_rad"]
        assert len(d["rows"])==len({r["target_id"] for r in d["rows"]})==4
        unreachable,=[r for r in d["rows"] if r["position_status"]=="outside_reach_bound"]
        assert unreachable["original"]["position_status"]=="outside_reach_bound"
        assert unreachable["iterations"]==0 and unreachable["static"] is unreachable["stock"] is None


def test_independent_fk_and_weight_and_cad():
    r=json.loads(study.ARCHIVE.read_bytes())
    short,*_=study.sites.short.sources()
    stock=study.sites.short.loaded.replay.ticks.parent.stock
    kernel=stock.geometry.cad.require_kernel()
    for arm,d in zip((study.sites.short.loaded.assembly(),short),r["designs"],strict=True):
        for row in d["rows"]:
            if row["static"] is None:
                continue
            q=row["q_rad"]
            assert np.linalg.norm(forward_kinematics(arm,q).tool_position()-row["goal_m"])<=r["pose_tolerance_m"]
            assert row["goal_m"]==row["original"]["goal_m"]
            np.testing.assert_allclose(joint_torques(arm,q,2700.,tip_force_n=.125*gravity_vector()),
                                       row["static"]["holding_nm"],atol=1e-10)
            assert row["passes"]==all(row["checks"].values())
            assert row["original"]["checks"]["nonadjacent_stock"] is False
        witness=d["rows"][0]
        direct=[p for p in stock.geometry.contacts(arm,witness["q_rad"],kernel) if not p["adjacent"]]
        assert len(direct)==len(witness["stock"])==10
        assert [(p["pair"],p["status"],p["distance_mm"]) for p in direct]==[
            (p["pair"],p["status"],p["distance_mm"]) for p in witness["stock"]]
