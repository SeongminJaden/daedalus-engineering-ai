import hashlib
import json
import math

import numpy as np
import pytest
from projects.manipulator import embodiment_shelf_clone_midpoint_search as study


def test_roster_and_complete_evidence():
    r=json.loads(study.ARCHIVE.read_bytes())
    for file,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/file).read_bytes()).hexdigest()==sha
    assert [(c["joint"],c["offset_rad"]) for c in r["candidates"]]==[(j,d) for j in study.JOINTS for d in (-.25,.25)]
    start,end=np.array(r["start_q_rad"]),np.array(r["end_q_rad"])
    for c in r["candidates"]:
        via=(start+end)/2
        via[study.JOINTS.index(c["joint"])]+=c["offset_rad"]
        np.testing.assert_array_equal(via,c["via_rad"])
        assert math.dist(start,via)+math.dist(via,end)==pytest.approx(c["length_rad"])
        assert [x["index"] for x in c["rows"]]==list(range(65))
        assert c["passes"]==all(not s["failed"] for s in c["rows"])
        for s in c["rows"]:
            assert ("stock" in s["failed"])==bool(s["failed_pairs"])
            assert ("holding" in s["failed"])==(s["holding_nm"]>4)
            assert ("stress" in s["failed"])==(s["stress_pa"]>100000)
            assert ("displacement" in s["failed"])==(s["displacement_m"]>0.5e-6)
    assert study.select(r["candidates"])==r["selected"]


def test_independent_midpoint_cad_and_holding():
    r=json.loads(study.ARCHIVE.read_bytes())
    seq=study.vias.parent.roster.prior.sequence
    arm=seq.loaded.assembly()
    measure=seq.sites.short.schedule.stock_evaluator(arm)
    for c in r["candidates"]:
        q=np.array(c["via_rad"])
        record=c["rows"][32]
        pairs=measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
        assert seq.loaded.digest(pairs)==record["stock_sha256"]
        tau=seq.loaded.payload.torque(arm,q,np.zeros(6),np.zeros(6),r["payload_kg"])
        assert max(abs(tau))==pytest.approx(record["holding_nm"])


def test_selection_rejects_failed_and_incomplete_candidates():
    complete=[dict(failed=[]) for _ in range(65)]
    failed=complete[:-1]+[dict(failed=["stock"])]
    def candidate(name,length,rows):
        return dict(id=name,length_rad=length,rows=rows)
    cases=[candidate("incomplete",0,complete[:-1]),candidate("failed",1,failed)]
    assert study.select(cases) is None
    cases.extend([candidate("longer",3,complete),candidate("shorter",2,complete),candidate("tie",2,complete)])
    assert study.select(cases)=="shorter"
