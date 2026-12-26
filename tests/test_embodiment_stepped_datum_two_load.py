import json
import numpy as np
import pytest
from projects.manipulator import embodiment_stepped_datum_two_load as m


def test_canonical_regeneration():
    assert (json.dumps(m.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==m.ARCHIVE.read_bytes()


def test_paired_goals_releases_and_unmodified_choices():
    d=json.loads(m.ARCHIVE.read_bytes())
    high=m.source.radial.previous.pinned(m.heavy.ARCHIVE,m.STEPPED_SHA)
    low=m.source.radial.previous.pinned(m.control16.ARCHIVE,m.loaded_trial.BASE_SHA)
    assert d["original_seal_sha256"]==high["pre_inference_seal_sha256"]
    for w,c in d["cases"].items():
        assert c["start_sha256"]==low["routes"][w]["start_sha256"]!=high["cases"][w]["start_sha256"]
        assert len(c["marks"])==3
        for a,b in zip(c["marks"],high["cases"][w]["marks"],strict=True):
            assert a["goal_m"]==b["goal_m"] and a["start"]==low["routes"][w]["replayed_legs"][0]["start"]
            if a["run"]:
                assert a["run"]["trace_sha256"]==m.source.digest(a["run"]["trace"])
    for name,row in d["contexts"].items():
        assert row["frozen_wall"]==high["bindings"][name]["wall"]
        for w,pair in row["fixed"].items():
            assert pair["at_150g"]==high["contexts"][name]["fixed"][w]


def test_payload_command_witness_and_censored_outcomes():
    d=json.loads(m.ARCHIVE.read_bytes())
    for w,c in d["cases"].items():
        row=next(r for r in c["marks"] if r["run"])
        ref,vref,aref=m.prep.loaded.reference([row["start"]["reference_q_rad"],row["ik"]["retarget_q_rad"]],[16],0)
        q,v=np.array(row["start"]["q_rad"]),np.array(row["start"]["qd_rad_s"])
        a=aref+36*(ref-q)+12*(vref-v)
        arm=m.source.transfer.wall.section_arm(m.source.radial.bc._changed_forearm_length(m.source.radial.bc.build_arm(),-.02),(40,80,float(w)))
        j,=[i for i,x in enumerate(arm.actuated_joints()) if x.name=="j2_shoulder"]
        def demand(mass):
            return m.prep.transfer.controller.compensate(m.prep.loaded.payload.torque(arm,q,v,a,mass),a,j,.0081162)
        assert demand(.125)==pytest.approx(row["run"]["trace"][0]["command"]["requested_nm"],abs=1e-10)
        assert np.linalg.norm(demand(.125)-demand(.15))>1e-4
    assert m.combined({"status":"passed"},{"status":"unassessed"})=="unassessed"
    assert m.combined({"status":"unassessed"},{"status":"failed"})=="failed"
