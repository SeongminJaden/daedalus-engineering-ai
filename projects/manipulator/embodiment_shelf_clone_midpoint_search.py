"""Six axis-aligned midpoint detours for the nominal shelf preparation connection."""
import json
import math
import numpy as np
from . import embodiment_shelf_clone_preparation_vias as vias

SHA = "ddbf171c4c7062ff2df9797041ff7bb8f03ebec14668f239244fda39f33831b7"
ARCHIVE = vias.ARCHIVE.with_name("embodiment-shelf-clone-midpoint-search-v1.json")
JOINTS = ("j1_base_yaw","j2_shoulder","j3_elbow")
OFFSETS = (-.25,.25)
N = 32


def select(candidates):
    passing = [c for c in candidates if all(not row["failed"] for row in c["rows"]) and len(c["rows"])==2*N+1]
    return min(passing,key=lambda c:c["length_rad"])["id"] if passing else None


def audit():
    parent=vias.parent
    seq=parent.roster.prior.sequence
    pin=parent.roster.prior.first.source.prior.bundle.pinned
    archived=pin(vias.ARCHIVE,SHA)
    direct=pin(parent.ARCHIVE,vias.SOURCE_SHA)
    arm=seq.loaded.assembly()
    design=seq.loaded.digest(arm.model_dump(mode="json"))
    if (archived["sources"][parent.ARCHIVE.name]!=vias.SOURCE_SHA or archived["design_sha256"]!=design
        or any(archived[k]!=direct[k] for k in ("policy_sha256","design_sha256","source_task_id","limits","payload_kg"))
        or tuple(j.name for j in arm.actuated_joints()[:3])!=JOINTS or archived["passing"]):
        raise ValueError("Unmatched controls, stock model or joint ordering")
    start,end=map(np.array,(archived["start_q_rad"],archived["end_q_rad"]))
    measure=seq.sites.short.schedule.stock_evaluator(arm)
    section=seq.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    def sample(q):
        pairs=measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
        load=seq.sites.short.gravity.static_at(arm,section,elbow,q,archived["payload_kg"])
        verdict=parent.checks(arm,q,load,pairs,archived["limits"])
        return dict(q_sha256=seq.loaded.digest([design,q.tolist()]),holding_nm=load["torque_nm"],stress_pa=load["stress_pa"],
                    displacement_m=load["displacement_m"],gap_mm=min(p["distance_mm"] for p in pairs),
                    stock_sha256=seq.loaded.digest(pairs),failed=[k for k,v in verdict.items() if not v],
                    failed_pairs=[p for p in pairs if p["status"]!="positive_gap"])
    endpoints=[sample(start),sample(end)]
    for index,row in zip((0,-1),endpoints):
        reference=direct["rows"][index]
        if row["q_sha256"]!=seq.loaded.digest([design,reference["q_rad"]]) or row["stock_sha256"]!=reference["stock_sha256"] or row["failed"]:
            raise ValueError("Preparation endpoint mismatch")
    candidates=[]
    for j,name in enumerate(JOINTS):
        for offset in OFFSETS:
            via=(start+end)/2
            via[j]+=offset
            rows=[]
            for i in range(2*N+1):
                a,b,local=(start,via,i) if i<=N else (via,end,i-N)
                u=local/N
                sample_row=endpoints[0] if i==0 else endpoints[1] if i==2*N else sample((1-u)*a+u*b)
                rows.append(dict(index=i,**sample_row))
            candidates.append(dict(id=f"{name}_{offset:+.2f}",joint=name,offset_rad=offset,via_rad=via.tolist(),
                                   length_rad=math.dist(start,via)+math.dist(via,end),rows=rows,
                                   passes=all(not r["failed"] for r in rows)))
    return dict(schema="daedalus.shelf_midpoint_search.v1",sources={vias.ARCHIVE.name:SHA,parent.ARCHIVE.name:vias.SOURCE_SHA},
                **{k:archived[k] for k in ("source_task_id","design_sha256","policy_sha256","limits","payload_kg","start_q_rad","end_q_rad")},
                intervals_per_segment=N,original_failed_indices=direct["failed_indices"],archived_vias_passing=archived["passing"],
                candidates=candidates,selected=select(candidates),
                selection_rule="Shortest two-segment Euclidean joint distance among full sampled passes; roster order for ties.",
                dynamic_replay=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
