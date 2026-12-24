import hashlib
import json
import numpy as np
from core.assembly import gravity_vector,joint_torques
from projects.manipulator import embodiment_detour_site_via as study


def test_anchored_paths_and_all_verdicts():
    r=json.loads(study.ARCHIVE.read_bytes())
    source=study.SOURCE.read_bytes()
    assert hashlib.sha256(source).hexdigest()==r["source_sha256"]==study.SHA
    d,=[s for s in json.loads(source)["designs"] if s["design"]=="short"]
    assert set(study.OFFSETS)=={c["name"] for c in r["cases"]}
    assert len(r["cases"])==4
    for c in r["cases"]:
        rows=c["samples"]
        assert len(rows)==33 and rows[0]==d["samples"][0] and rows[-1]==d["samples"][-1]
        via=np.array(d["samples"][12]["q_rad"])+study.OFFSETS[c["name"]]
        np.testing.assert_array_equal(via,rows[12]["q_rad"])
        for i,row in enumerate(rows):
            a,b,u=(r["start_q_rad"],via,i/12) if i<=12 else (via,r["end_q_rad"],(i-12)/20)
            np.testing.assert_allclose(row["q_rad"],np.array(a)+u*(np.array(b)-a),atol=1e-15,rtol=0.)
            assert len(row["pairs"])==10
        failures={k:[row["index"] for row in rows if not row["checks"][k]] for k in rows[0]["checks"]}
        assert failures==c["failed_indices"] and c["all_sampled_checks_pass"]==(not any(failures.values()))


def test_peak_gravity_and_smallest_gap():
    r=json.loads(study.ARCHIVE.read_bytes())
    short=study.direct.postures.sites.short
    arm,*_=short.sources()
    geo=short.loaded.replay.ticks.parent.stock.geometry
    kernel=geo.cad.require_kernel()
    for c in r["cases"]:
        peak=max(c["samples"],key=lambda s:s["static"]["torque_nm"])
        tau=joint_torques(arm,peak["q_rad"],2700.,tip_force_n=.125*gravity_vector())
        np.testing.assert_allclose(tau,peak["static"]["holding_nm"],atol=1e-10)
        near=min(c["samples"],key=lambda s:min(p["distance_mm"] for p in s["pairs"]))
        direct=[p for p in geo.contacts(arm,near["q_rad"],kernel) if not p["adjacent"]]
        assert [(p["pair"],p["status"],p["distance_mm"]) for p in direct]==[
            (p["pair"],p["status"],p["distance_mm"]) for p in near["pairs"]]
