import json
import numpy as np
import pytest
from projects.manipulator import embodiment_rivet_payload_transfer as study


def test_pinned_regeneration_no_fitting(monkeypatch):
    def forbidden(*args):
        pytest.fail("Evaluation may not fit")
    monkeypatch.setattr(study.ancestor,"fit",forbidden)
    d=study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_release_identity_and_phase_continuity():
    d=json.loads(study.ARCHIVE.read_text())
    for c in d["cases"].values():
        assert c["loads"]["125"]["legs"][0]["start"]==c["loads"]["150"]["legs"][0]["start"]
        for experiment in c["loads"].values():
            a,b=experiment["legs"]
            if a["status"]=="passed":
                assert b["start"]=={k:a["run"]["trace"][-1][k] for k in study.rail.STATE}
            else:
                assert b["run"] is None and b["status"]=="blocked"
            assert experiment["evidence"]["passed_marks"]==sum(leg["status"]=="passed" for leg in (a,b))
    assert d["both_loads_eligible"]==[w for w,c in d["cases"].items() if all(r["evidence"]["eligible"] for r in c["loads"].values())]


def test_first_tick_load_increment_is_point_mass_dynamics():
    d=json.loads(study.ARCHIVE.read_text())
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for wall,c in d["cases"].items():
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        a,b=(c["loads"][load]["legs"][0] for load in ("125","150"))
        assert a["decision"]==b["decision"] and a["ik"]==b["ik"]
        state=a["start"]
        q,v=np.array(state["q_rad"]),np.array(state["qd_rad_s"])
        ref,speed,acc=study.physical.loaded.reference([state["reference_q_rad"],a["ik"]["retarget_q_rad"]],[16],0)
        demand=acc+36*(ref-q)+12*(speed-v)
        m,g,bias=study.physical.point.terms(arm,q,v,.025)
        diff=np.subtract(b["run"]["trace"][0]["command"]["requested_nm"],a["run"]["trace"][0]["command"]["requested_nm"])
        np.testing.assert_allclose(diff,m@demand+g+bias,atol=1e-12,rtol=0)
