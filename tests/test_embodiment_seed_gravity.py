import hashlib
import json
import numpy as np
import pytest
from core.assembly import forward_kinematics,gravity_vector
from projects.manipulator import embodiment_seed_gravity as m


def test_bytes_hash_and_complete_roster():
    raw=(m.prior.DATA/m.SOURCE).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==m.SHA
    parent=json.loads(raw)
    d=m.study()
    assert (m.prior.DATA/"embodiment-seed-gravity-v1.json").read_bytes()==(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    expected={(s["seed_id"],r["target_id"]) for s in parent["seeds"] for r in parent["baseline_rows"]}
    assert len(d["rows"])==len(expected)==52 and expected=={(r["seed_id"],r["target_id"]) for r in d["rows"]}
    for r,o in zip(d["rows"],parent["rows"],strict=True):
        assert r["source_row_sha256"]==m.prior._digest(o) and r["status"]==o["status"]


def test_independent_gravitational_potential_gradient():
    d=m.study()
    arm=m.prior.build_arm()
    def energy(q):
        fk=forward_kinematics(arm,q)
        total=0.
        for link in arm.links:
            tf=fk.link_transforms[link.name]
            com=tf[:3,:3]@link.com_local()+tf[:3,3]
            total-=link.mass_kg(m.DENSITY)*gravity_vector()@com
        return total
    h=1e-5
    for r in d["rows"]:
        if r["holding"] is None:
            continue
        q=np.array(r["holding"]["q_rad"])
        tau=[(energy(q+h*e)-energy(q-h*e))/(2*h) for e in np.eye(arm.dof)]
        np.testing.assert_allclose(tau,r["holding"]["signed_nm"],atol=2e-9,rtol=1e-8)
        assert r["holding"]["peak_joint"]=="j2_shoulder"


def test_refused_rows_are_never_scored(monkeypatch):
    src=json.loads((m.prior.DATA/m.SOURCE).read_bytes())
    rejects=[r for r in src["rows"] if r["status"]=="outside_reach_bound"]
    assert len(rejects)==13
    monkeypatch.setattr(m,"joint_torques",lambda *_:pytest.fail("Refused pose was scored"))
    for r in rejects:
        assert m.assess(None,[],r) is None
    output=json.loads((m.prior.DATA/"embodiment-seed-gravity-v1.json").read_bytes())
    rows=[r for r in output["rows"] if r["status"]=="outside_reach_bound"]
    assert len(rows)==13 and all(r["assessment"]=="unassessed" and r["holding"] is None for r in rows)
