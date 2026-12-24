import hashlib
import itertools
import json
import math

import numpy as np
from projects.manipulator import embodiment_shelf_preparation_graph as study


def test_finite_graph_and_cached_decisions():
    r=json.loads(study.ARCHIVE.read_bytes())
    for name,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==sha
    assert len(r["nodes"])==8 and len(r["edges"])==15 and len(r["routes"])==9
    assert len(r["samples"])<=8+15*15
    seq=study.prior.vias.parent.roster.prior.sequence
    for edge in r["edges"]:
        a,b=map(np.array,(r["nodes"][edge["a"]],r["nodes"][edge["b"]]))
        assert len(edge["samples"])==17
        for i,index in enumerate(edge["samples"]):
            q=(1-i/16)*a+i/16*b
            assert r["samples"][index]["q_sha256"]==seq.loaded.digest([r["design_sha256"],q.tolist()])
        fails=[i for i,index in enumerate(edge["samples"]) if r["samples"][index]["failed"]]
        assert fails==edge["failed_indices"] and edge["passes"]==(not fails)
    eligible=[p for p in r["routes"] if not p["rejected_edges"]]
    assert r["selected"]==(min(eligible,key=lambda p:p["length_rad"])["nodes"] if eligible else None)


def test_cad_spot_and_solver_rejects_disconnected_graph():
    r=json.loads(study.ARCHIVE.read_bytes())
    e=next(edge for edge in r["edges"] if any(r["samples"][i]["failed_pairs"] for i in edge["samples"]))
    k=next(k for k,i in enumerate(e["samples"]) if r["samples"][i]["failed_pairs"])
    q=(1-k/16)*np.array(r["nodes"][e["a"]])+k/16*np.array(r["nodes"][e["b"]])
    seq=study.prior.vias.parent.roster.prior.sequence
    pairs=seq.sites.short.schedule.stock_evaluator(seq.loaded.assembly())(dict(tick=0,q_rad=q.tolist()))["pairs"]
    assert [p for p in pairs if p["status"]!="positive_gap"]==r["samples"][e["samples"][k]]["failed_pairs"]
    layers=[["s"],["a","b"],["t"]]
    edges=[dict(a=a,b=b,length_rad=(1 if "b" in (a,b) else 2),passes=True)
           for left,right in zip(layers,layers[1:]) for a,b in itertools.product(left,right)]
    assert study.routes(layers,edges)[1]==["s","b","t"]
    for edge in edges:
        edge["passes"]=edge["b"]!="t"
    assert study.routes(layers,edges)[1] is None
