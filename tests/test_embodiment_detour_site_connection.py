import hashlib
import json
import numpy as np
from core.assembly import joint_torques,gravity_vector
from projects.manipulator import embodiment_detour_site_connection as study


def test_pairing_grid_and_endpoint_parity():
    src=json.loads(study.SOURCE.read_bytes())
    r=json.loads(study.ARCHIVE.read_bytes())
    assert hashlib.sha256(study.SOURCE.read_bytes()).hexdigest()==r["source_sha256"]==study.SHA
    for d,base in zip(r["designs"],src["designs"],strict=True):
        endpoint=base["rows"][0]
        assert d["design_sha256"]==base["design_sha256"] and d["target_id"]==endpoint["target_id"]
        assert d["samples"][0]["q_rad"]==base["seed_q_rad"]!=d["numerical_ik_seed_rad"]
        assert d["samples"][-1]["q_rad"]==endpoint["q_rad"]
        assert d["samples"][-1]["pairs"]==endpoint["stock"] and d["samples"][-1]["static"]==endpoint["static"]
        assert [s["index"] for s in d["samples"]]==list(range(33))
        for i,s in enumerate(d["samples"]):
            expected=np.array(d["start_q_rad"])+(i/32)*(np.array(d["end_q_rad"])-d["start_q_rad"])
            np.testing.assert_allclose(s["q_rad"],expected,rtol=0.,atol=5e-16)
            assert len(s["pairs"])==10
        assert d["failed_indices"]=={k:[s["index"] for s in d["samples"] if not s["checks"][k]]
                                    for k in d["samples"][0]["checks"]}


def test_independent_clearance_and_gravity():
    r=json.loads(study.ARCHIVE.read_bytes())
    short=study.postures.sites.short
    short_arm,*_=short.sources()
    geo=short.loaded.replay.ticks.parent.stock.geometry
    kernel=geo.cad.require_kernel()
    for arm,d in zip((short.loaded.assembly(),short_arm),r["designs"],strict=True):
        assert not d["failed_indices"]["nonadjacent_stock"]
        s=max(d["samples"],key=lambda sample:sample["static"]["torque_nm"])
        assert s["static"]["torque_nm"]>d["limits"]["torque_cap_nm"]
        pairs=[p for p in geo.contacts(arm,s["q_rad"],kernel) if not p["adjacent"]]
        assert [(p["pair"],p["status"],p["common_volume_mm3"]) for p in pairs]==[
            (p["pair"],p["status"],p["common_volume_mm3"]) for p in s["pairs"]]
        np.testing.assert_allclose(joint_torques(arm,s["q_rad"],2700.,tip_force_n=.125*gravity_vector()),
                                   s["static"]["holding_nm"],atol=1e-10)
