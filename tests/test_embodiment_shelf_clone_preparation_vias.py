import hashlib
import json

import numpy as np
import pytest
from projects.manipulator import embodiment_shelf_clone_preparation_vias as study


def test_pinned_phase_roster_and_results():
    r=json.loads(study.ARCHIVE.read_bytes())
    for file,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/file).read_bytes()).hexdigest()==sha
    assert [(c["phase"],c["tick"]) for c in r["candidates"]]==[("first",120),("hold",128),("second",148)]
    assert r["straight_failed_indices"]==list(range(8,19))
    assert r["dynamic_replay"] is None
    for c in r["candidates"]:
        a,b=c["segments"]
        assert len(a)==len(b)==33
        assert a[-1]["pose_sha256"]==b[0]["pose_sha256"]==c["via_sha256"]
        rows=a+b[1:]
        for s in rows:
            assert ("stock" in s["failed"])==bool(s["failed_pairs"])
            assert ("holding" in s["failed"])==(s["peak_holding_nm"]>r["limits"]["torque_cap_nm"])
            assert ("stress" in s["failed"])==(s["stress_pa"]>r["limits"]["stress_limit_pa"])
            assert ("displacement" in s["failed"])==(s["displacement_m"]>r["limits"]["displacement_limit_m"])
        assert c["failed_pose_count"]==sum(bool(s["failed"]) for s in rows)
        assert c["passes"]==(c["failed_pose_count"]==0)
    assert r["passing"]==[c["phase"] for c in r["candidates"] if c["passes"]]


def test_interior_cad_and_load_witness():
    r=json.loads(study.ARCHIVE.read_bytes())
    c=r["candidates"][-1]
    idx=13
    sample=c["segments"][1][idx]
    q=(np.array(c["via_rad"])*(32-idx)+np.array(r["end_q_rad"])*idx)/32
    seq=study.parent.roster.prior.sequence
    arm=seq.loaded.assembly()
    measure=seq.sites.short.schedule.stock_evaluator(arm)
    pairs=measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
    assert seq.loaded.digest(pairs)==sample["stock_sha256"]
    assert min(p["distance_mm"] for p in pairs)==sample["gap_mm"]
    tau=seq.loaded.payload.torque(arm,q,np.zeros(6),np.zeros(6),r["payload_kg"])
    assert max(abs(tau))==pytest.approx(sample["peak_holding_nm"],abs=1e-12)
