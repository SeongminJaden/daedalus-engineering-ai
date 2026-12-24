"""Two-round, budget-limited repair of a failed edge in the pinned shelf preparation graph."""
import itertools
import json
import math

import numpy as np
from . import embodiment_shelf_preparation_graph as graph

SHA = "bb79a3cd2c2b39f6312e1c4b96104c0f04bb4d41a82432d1ee42bf4d821c810d"
ARCHIVE = graph.ARCHIVE.with_name("embodiment-shelf-preparation-local-repair-v1.json")
N = 16
BUDGET = 128
# (shoulder, elbow) offsets in radians; the second round uses half the first step.
STEPS = ((-.125,.25),(.125,-.25))


def score(path,edges):
    chain=[edges[p] for p in zip(path,path[1:])]
    return (sum(not e["passes"] for e in chain), sum(len(e["failed_indices"]) for e in chain),
            math.fsum(e["length_rad"] for e in chain))


def split_fraction(indices):
    # Longest consecutive run, earliest on ties. Keep inserted points strictly interior.
    runs=[list(v) for _,v in itertools.groupby(enumerate(indices),lambda p:p[1]-p[0])]
    longest=max(runs,key=len)
    return max(1,min(N-1,(longest[0][1]+longest[-1][1])/2))/N


def audit():
    parent=graph.prior.vias.parent
    seq=parent.roster.prior.sequence
    pin=parent.roster.prior.first.source.prior.bundle.pinned
    base=pin(graph.ARCHIVE,SHA)
    arm=seq.loaded.assembly()
    if (base["selected"] is not None or base["intervals_per_edge"]!=N
            or base["design_sha256"]!=seq.loaded.digest(arm.model_dump(mode="json"))
            or base["payload_kg"]!=seq.loaded.MASS):
        raise ValueError("Different baseline graph, model or payload")
    nodes={k:np.asarray(v) for k,v in base["nodes"].items()}
    edges={(e["a"],e["b"]):e for e in base["edges"]}
    inherited={s["q_sha256"]:s for s in base["samples"]}
    cache={}
    measure=seq.sites.short.schedule.stock_evaluator(arm)
    props=seq.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    def sample(q):
        sha=seq.loaded.digest([base["design_sha256"],q.tolist()])
        if sha in inherited:
            return sha,inherited[sha]["failed"]
        if sha not in cache:
            if len(cache)>=BUDGET:
                raise RuntimeError("Exceeded fixed new-pose budget")
            pairs=measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
            load=seq.sites.short.gravity.static_at(arm,props,elbow,q,base["payload_kg"])
            checks=parent.checks(arm,q,load,pairs,base["limits"])
            cache[sha]=dict(holding_nm=load["torque_nm"],stress_pa=load["stress_pa"],displacement_m=load["displacement_m"],
                            gap_mm=min(p["distance_mm"] for p in pairs),stock_sha256=seq.loaded.digest(pairs),
                            failed=[k for k,v in checks.items() if not v],failed_pairs=[p for p in pairs if p["status"]!="positive_gap"])
        return sha,cache[sha]["failed"]
    def edge(a,b):
        results=[sample((1-i/N)*nodes[a]+i/N*nodes[b]) for i in range(N+1)]
        failed=[i for i,(_,f) in enumerate(results) if f]
        return dict(a=a,b=b,length_rad=math.dist(nodes[a],nodes[b]),samples=[s for s,_ in results],
                    failed_indices=failed,passes=not failed)
    path=min((r["nodes"] for r in base["routes"]),key=lambda p:score(p,edges))
    initial=path
    rounds=[]
    new_edges=[]
    stop="round_budget_exhausted"
    for depth in (1,2):
        chain=list(zip(path,path[1:]))
        index=max(range(len(chain)),key=lambda i:len(edges[chain[i]]["failed_indices"]))
        a,b=chain[index]
        fraction=split_fraction(edges[a,b]["failed_indices"])
        center=(1-fraction)*nodes[a]+fraction*nodes[b]
        candidates=[]
        for sign,(shoulder,elbow_offset) in enumerate(STEPS):
            name=f"repair_{depth}_{sign}"
            q=center.copy()
            q[1]+=shoulder/depth
            q[2]+=elbow_offset/depth
            nodes[name]=q
            for left,right in ((a,name),(name,b)):
                e=edge(left,right)
                edges[left,right]=e
                new_edges.append(e)
            trial=path[:index+1]+[name]+path[index+1:]
            candidates.append(dict(path=trial,score=score(trial,edges)))
        best=min(candidates,key=lambda r:r["score"])
        rounds.append(dict(parent_path=path,parent_score=score(path,edges),split_edge=[a,b],fraction=fraction,trials=candidates))
        if best["score"][0]==0:
            path=best["path"]
            stop="sampled_pass"
            break
        if best["score"][:2]>=score(path,edges)[:2]:
            stop="no_discrete_improvement"
            break
        path=best["path"]
    return dict(schema="daedalus.shelf_preparation_local_repair.v1",graph_sha256=SHA,
                **{k:base[k] for k in ("design_sha256","source_task_id","policy_sha256","payload_kg","limits")},
                initial_path=initial,rounds=rounds,new_nodes={k:v.tolist() for k,v in nodes.items() if k not in base["nodes"]},
                new_edges=new_edges,new_samples=cache,pose_budget=BUDGET,round_cap=2,intervals_per_edge=N,stop=stop,
                best_attempt=path,best_score=score(path,edges),selected=path if stop=="sampled_pass" else None,
                dynamic_replay=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
