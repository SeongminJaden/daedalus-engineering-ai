"""Add a single early knot to the paired detour that failed only at parent index three."""
import json
import numpy as np
from . import embodiment_sequential_combined_detour as prior

SOURCE_SHA = "dee6bf1920a5f8c69a1e6b89b6512635a2c3cf49a0e26dd1aebe36b7492d0078"
SOURCE_PATH = prior.SOURCE_PATH.with_name("embodiment-sequential-combined-detour-v1.json")
OFFSETS = ((-.125,.125),(-.125,-.125),(.125,-.125))
GRID = tuple(i/2 for i in range(16)) + tuple(range(8,33))


def audit():
    parent = prior.prior.prior.parent
    old = parent.dynamics.paired.bundle.pinned(SOURCE_PATH,SOURCE_SHA)
    selected, = [c for c in old["candidates"] if c["failed_indices"]==[3]
                 and c["shoulder_elbow_rad"]==[-.25,-.25]]
    fixed = [old["states"][k]["q_rad"] for k in selected["states"]]
    arm = parent.stock._changed_forearm_length(parent.stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    design = parent.digest(arm.model_dump(mode="json"))
    if design != old["identities"]["plant"]:
        raise ValueError("Unexpected CAD assembly")
    kernel = parent.stock.geometry.cad.require_kernel()
    states, cases = {}, []
    # The zero-offset row measures the parent on exactly the same denser early grid.
    for shoulder,elbow in ((0.,0.),*OFFSETS):
        early=np.array(fixed[3])
        early[1:3]+=[shoulder,elbow]
        samples = np.linspace(fixed[0],early,6,endpoint=False).tolist()
        samples += np.linspace(early,fixed[8],10,endpoint=False).tolist() + fixed[8:]
        if not shoulder and not elbow:
            for i in range(8):
                samples[2*i]=fixed[i]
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
        if keys[0]!=selected["states"][0] or keys[16:]!=selected["states"][8:]:
            raise ValueError("Changed a protected knot")
        failures=[u for u,k in zip(GRID,keys,strict=True) if not states[k]["within_limits"] or
                  any(p["status"]!="positive_gap" for p in states[k]["pairs"])]
        cases.append(dict(role="candidate" if shoulder or elbow else "parent_control",
                          extra_shoulder_elbow_rad=[shoulder,elbow],early_waypoint_q_rad=early.tolist(),
                          state_ids=keys,failed_parent_indices=failures,passes=not failures))
    return dict(schema="daedalus.sequential_early_waypoint.v1",source_sha256=SOURCE_SHA,
                route=old["route"],identities=old["identities"],policy_requests_sha256=old["policy_requests_sha256"],
                parent_midpoint_rad=selected["midpoint_q_rad"],parent_indices=GRID,states=states,cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
