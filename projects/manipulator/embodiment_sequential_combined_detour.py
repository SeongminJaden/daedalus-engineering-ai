"""Test four fixed shoulder/elbow midpoint offsets on the archived lateral planner route."""
import json
import numpy as np
from . import embodiment_sequential_waypoint_detour as prior

SOURCE_SHA = "fc19a796757e4d7e9d603dea056a5c525013e32bf3373fd108a16d3fd69ee7b6"
SOURCE_PATH = prior.SOURCE_PATH.with_name("embodiment-sequential-waypoint-detour-v1.json")
OFFSETS = ((-.125,-.125),(-.125,-.25),(-.25,-.125),(-.25,-.25))


def audit():
    parent = prior.prior.parent
    old = parent.dynamics.paired.bundle.pinned(SOURCE_PATH,SOURCE_SHA)
    arm = parent.stock._changed_forearm_length(parent.stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    design = parent.digest(arm.model_dump(mode="json"))
    if design != old["identities"]["plant"]:
        raise ValueError("Different plant")
    direct, = [c for c in old["candidates"] if c["label"]=="direct"]
    kernel = parent.stock.geometry.cad.require_kernel()
    states, candidates = {}, []
    for shoulder, elbow in OFFSETS:
        midpoint, samples = prior.path(*old["joint_knots"],slice(1,3),np.array([shoulder,elbow]))
        keys=[]
        for q in samples:
            key=parent.digest([design,q])
            keys.append(key)
            if key in states:
                continue
            if key in old["states"]:
                states[key]=old["states"][key]
                continue
            valid=arm.within_limits(q,tol=0.)
            pairs=None
            if valid:
                pairs=[{k:v for k,v in p.items() if k!="adjacent"}
                       for p in parent.stock.geometry.contacts(arm,q,kernel) if not p["adjacent"]]
            states[key]=dict(q_rad=q,within_limits=valid,pairs=pairs)
        if keys[0]!=direct["states"][0] or keys[16:]!=direct["states"][16:]:
            raise ValueError("Changed start, endpoint or second leg")
        failed=[i for i,k in enumerate(keys) if not states[k]["within_limits"] or
                any(p["status"]!="positive_gap" for p in states[k]["pairs"])]
        candidates.append(dict(shoulder_elbow_rad=[shoulder,elbow],midpoint_q_rad=midpoint,
                               states=keys,failed_indices=failed,passes=not failed))
    return dict(schema="daedalus.sequential_combined_detour.v1",source_sha256=SOURCE_SHA,
                identities=old["identities"],route=old["route"],policy_requests_sha256=old["policy_requests_sha256"],
                joint_knots=old["joint_knots"],states=states,candidates=candidates)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
