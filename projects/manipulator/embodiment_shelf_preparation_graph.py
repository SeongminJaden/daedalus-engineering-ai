"""Fixed layered preparation graph with coupled shoulder/elbow offsets and cached pose checks."""
import itertools
import json
import math

import numpy as np
from . import embodiment_shelf_clone_midpoint_search as prior

SHA = "27ad3cf94fab73d41910aaab06871d2b259b7546aaec0b77c1b4ac85f40a8efb"
ARCHIVE = prior.ARCHIVE.with_name("embodiment-shelf-preparation-graph-v1.json")
INTERVALS = 16
OFFSETS = (0.,-.25,.25)


def graph(start,end):
    nodes={"start":start,"end":end}
    layers=[["start"]]
    for layer,f in enumerate((1/3,2/3),1):
        names=[]
        for offset in OFFSETS:
            name=f"L{layer}_{offset:+.2f}"
            q=(1-f)*start+f*end
            q[1]+=offset
            q[2]-=offset
            nodes[name]=q
            names.append(name)
        layers.append(names)
    return nodes,layers+[["end"]]


def routes(layers,edges):
    lookup={(e["a"],e["b"]):e for e in edges}
    rows=[]
    for path in itertools.product(*layers):
        path_edges=[lookup[k] for k in zip(path,path[1:])]
        rows.append(dict(nodes=list(path),length_rad=math.fsum(e["length_rad"] for e in path_edges),
                         rejected_edges=[[e["a"],e["b"]] for e in path_edges if not e["passes"]]))
    available=[r for r in rows if not r["rejected_edges"]]
    return rows,min(available,key=lambda r:r["length_rad"])["nodes"] if available else None


def audit():
    parent=prior.vias.parent
    seq=parent.roster.prior.sequence
    pin=parent.roster.prior.first.source.prior.bundle.pinned
    ctrl=pin(prior.ARCHIVE,SHA)
    direct=pin(parent.ARCHIVE,prior.vias.SOURCE_SHA)
    arm=seq.loaded.assembly()
    if (ctrl["selected"] is not None or ctrl["sources"][parent.ARCHIVE.name]!=prior.vias.SOURCE_SHA
            or any(ctrl[k]!=direct[k] for k in ("source_task_id","design_sha256","policy_sha256","limits","payload_kg"))
            or ctrl["design_sha256"]!=seq.loaded.digest(arm.model_dump(mode="json"))
            or tuple(j.name for j in arm.actuated_joints()[:3])!=prior.JOINTS):
        raise ValueError("Different preparation control or robot")
    caps=ctrl["limits"]
    measure=seq.sites.short.schedule.stock_evaluator(arm)
    section=seq.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    samples=[]
    cache={}
    def pose(q):
        key=tuple(q)
        if key not in cache:
            pairs=measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
            load=seq.sites.short.gravity.static_at(arm,section,elbow,q,ctrl["payload_kg"])
            flags=parent.checks(arm,q,load,pairs,caps)
            cache[key]=len(samples)
            samples.append(dict(q_sha256=seq.loaded.digest([ctrl["design_sha256"],q.tolist()]),
                stock_sha256=seq.loaded.digest(pairs),min_gap_mm=min(p["distance_mm"] for p in pairs),
                holding_nm=load["torque_nm"],stress_pa=load["stress_pa"],displacement_m=load["displacement_m"],
                failed=[k for k,v in flags.items() if not v],failed_pairs=[p for p in pairs if p["status"]!="positive_gap"]))
        return cache[key]
    nodes,layers=graph(np.array(ctrl["start_q_rad"]),np.array(ctrl["end_q_rad"]))
    for name,base in zip(("start","end"),(direct["rows"][0],direct["rows"][-1])):
        sample=samples[pose(nodes[name])]
        if nodes[name].tolist()!=base["q_rad"] or sample["stock_sha256"]!=base["stock_sha256"] or sample["failed"]:
            raise ValueError("Endpoint parity failed")
    edges=[]
    for left,right in zip(layers,layers[1:]):
        for a,b in itertools.product(left,right):
            u,v=nodes[a],nodes[b]
            ids=[pose((1-i/INTERVALS)*u+(i/INTERVALS)*v) for i in range(INTERVALS+1)]
            failures=[i for i,s in enumerate(ids) if samples[s]["failed"]]
            edges.append(dict(a=a,b=b,length_rad=math.dist(u,v),samples=ids,failed_indices=failures,passes=not failures))
    paths,selected=routes(layers,edges)
    return dict(schema="daedalus.shelf_preparation_graph.v1",sources={prior.ARCHIVE.name:SHA,parent.ARCHIVE.name:prior.vias.SOURCE_SHA},
                **{k:ctrl[k] for k in ("source_task_id","design_sha256","policy_sha256","limits","payload_kg")},
                layers=layers,nodes={k:v.tolist() for k,v in nodes.items()},intervals_per_edge=INTERVALS,
                samples=samples,edges=edges,routes=paths,selected=selected,dynamic_replay=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
