import hashlib
import json
import numpy as np
from core.assembly import forward_kinematics,gravity_vector
from projects.manipulator import embodiment_seed_payload as m


def test_pinned_sources_roster_and_archive():
    d=m.study()
    root=m.parent.prior.DATA
    assert (root/"embodiment-seed-payload-v1.json").read_bytes()==(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert all(hashlib.sha256((root/name).read_bytes()).hexdigest()==h for name,h in d["sources"].items())
    old=json.loads((root/m.PARENT).read_bytes())
    assert len(d["rows"])==52
    for r,p in zip(d["rows"],old["rows"],strict=True):
        assert (r["target_id"],r["seed_id"],r["status"])==(p["target_id"],p["seed_id"],p["status"])
        assert [e["payload_kg"] for e in r["loads"]]==list(m.MASSES)
        if p["holding"] is None:
            assert all(e["holding"] is None for e in r["loads"])
        else:
            assert r["loads"][0]["holding"]["signed_nm"]==p["holding"]["signed_nm"]


def test_loaded_jacobian_virtual_work_from_independent_fk_differences():
    d=m.study()
    old=json.loads((m.parent.prior.DATA/m.PARENT).read_bytes())
    arm=m.parent.prior.build_arm()
    h=1e-5
    for r,p in zip(d["rows"],old["rows"],strict=True):
        if p["holding"] is None:
            continue
        q=np.array(p["holding"]["q_rad"])
        xyz=lambda x:forward_kinematics(arm,x).tool_position()
        J=np.column_stack([(xyz(q+h*e)-xyz(q-h*e))/(2*h) for e in np.eye(6)])
        for e in r["loads"]:
            expected=-J.T@(e["payload_kg"]*gravity_vector())
            np.testing.assert_allclose(e["holding"]["increment_from_zero_nm"],expected,atol=2e-10)
            np.testing.assert_allclose(e["holding"]["signed_nm"],expected+p["holding"]["signed_nm"],atol=2e-10)


def test_ranges_and_ranks_only_include_assessed_controls():
    d=m.study()
    for s in d["summaries"]:
        rs=[r for r in d["rows"] if r["target_id"]==s["target_id"] and r["assessment"]=="assessed"]
        if not rs:
            assert s["ranking"]==[] and s["peak_range_nm"] is None and s["unassessed_count"]==13
            continue
        values={r["seed_id"]:max(map(abs,next(e["holding"]["signed_nm"] for e in r["loads"]
                    if e["payload_kg"]==s["payload_kg"]))) for r in rs}
        assert s["peak_range_nm"]==[min(values.values()),max(values.values())]
        assert len(s["ranking"])==13 and all(r["rank"]==1+sum(x<values[r["seed_id"]] for x in values.values()) for r in s["ranking"])
