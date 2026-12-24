import hashlib
import json
import math

import numpy as np
import pytest
from projects.manipulator import embodiment_shelf_preparation_local_repair as study


def test_budget_and_failed_edge_records():
    r=json.loads(study.ARCHIVE.read_bytes())
    raw=study.graph.ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==r["graph_sha256"]
    base=json.loads(raw)
    states={s["q_sha256"]:s for s in base["samples"]}
    assert not states.keys() & r["new_samples"].keys()
    states.update(r["new_samples"])
    nodes={**base["nodes"],**r["new_nodes"]}
    assert 0<len(r["new_samples"])<=r["pose_budget"]==128
    assert 0<len(r["rounds"])<=2 and len(r["new_edges"])==4*len(r["rounds"])
    seq=study.graph.prior.vias.parent.roster.prior.sequence
    edges={(e["a"],e["b"]):e for e in base["edges"]}
    for e in r["new_edges"]:
        a,b=map(np.array,(nodes[e["a"]],nodes[e["b"]]))
        assert len(e["samples"])==17
        for i,sha in enumerate(e["samples"]):
            q=(1-i/16)*a+i/16*b
            assert sha==seq.loaded.digest([r["design_sha256"],q.tolist()])
        assert e["failed_indices"]==[i for i,s in enumerate(e["samples"]) if states[s]["failed"]]
        assert e["passes"]==(not e["failed_indices"])
        edges[e["a"],e["b"]]=e
    for stage in r["rounds"]:
        assert list(study.score(stage["parent_path"],edges))==stage["parent_score"]
        for trial in stage["trials"]:
            assert list(study.score(trial["path"],edges))==trial["score"]
    assert (r["selected"] is not None)==(r["best_score"][0]==0)


def test_first_new_via_witness_and_split_rule():
    r=json.loads(study.ARCHIVE.read_bytes())
    seq=study.graph.prior.vias.parent.roster.prior.sequence
    q=np.array(r["new_nodes"]["repair_1_0"])
    src=r["new_samples"][seq.loaded.digest([r["design_sha256"],q.tolist()])]
    arm=seq.loaded.assembly()
    pairs=seq.sites.short.schedule.stock_evaluator(arm)(dict(tick=0,q_rad=q.tolist()))["pairs"]
    assert src["stock_sha256"]==seq.loaded.digest(pairs)
    tau=seq.loaded.payload.torque(arm,q,np.zeros(6),np.zeros(6),r["payload_kg"])
    assert max(abs(tau))==pytest.approx(src["holding_nm"])
    assert study.split_fraction([0,1,7,8,9])==8/16
    assert study.split_fraction([0])==1/16
