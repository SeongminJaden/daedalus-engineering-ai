"""Screen alternate inspection entry postures before replaying a direct approach."""
import json
import math
from itertools import product
import numpy as np
from . import embodiment_development_approach as prior

SOURCE = ("embodiment-development-approach-v1.json","cd53baa5a0249be432b8641954b029dd6271e4f757172ba7e57e86088552a6a0")
SEEDS = [(0.,s,e,0.,-.25,0.) for s,e in product((-.25,.5),( -1.5,-.5,.5,1.5))]


def screen(arm,target,seed):
    solve = prior.aligned.solve_position(arm,target,seed,1e-6,(10.,)*6,100,2700.)
    q = np.array(solve["retarget_q_rad"])
    endpoint = prior.transition.assess(arm,q,q,intervals=1)
    passes = solve["success"] and endpoint["passes_primary"]
    return dict(seed_rad=seed,ik=solve,endpoint=endpoint,qualifies=passes,
                candidate_sha256=prior.aligned._digest([arm.model_dump(mode="json"),target,seed,solve]))


def study():
    parent = prior.load(*SOURCE)
    aligned = prior.load(*prior.SOURCE)
    start = np.array(prior.aligned.SEED)
    rows=[]
    selected=[]
    for control,reference in zip(parent["cases"],aligned["cases"]):
        delta=control["forearm_change_m"]
        arm=prior.aligned._changed_forearm_length(prior.aligned.build_arm(),delta)
        candidates=[screen(arm,aligned["target_base_m"],seed) for seed in SEEDS]
        original=next(c for c in candidates if tuple(c["seed_rad"])==tuple(start))
        if original["ik"]!=reference["initial_ik"] or control["design_sha256"]!=prior.aligned._digest(arm.model_dump(mode="json")):
            raise ValueError("Entry control changed")
        row=dict(forearm_change_m=delta,design_sha256=control["design_sha256"],candidates=candidates,
                 original_candidate_sha256=original["candidate_sha256"],original_approach_passes=control["approach_passes"],
                 selected=None)
        rows.append(row)
        eligible=[c for c in candidates if c["qualifies"]]
        if eligible:
            best=max(eligible,key=lambda c:c["endpoint"]["worst"]["ground_m"]["margin"])
            end=np.array(best["ik"]["retarget_q_rad"])
            selected.append((row,arm,best,end))
    duration=max([parent["duration_s"]]+[.05*math.ceil(prior.required_duration(float(max(abs(q-start))))/.05) for _,_,_,q in selected])
    for row,arm,best,q in selected:
        travel=float(max(abs(q-start)))
        result=prior.transition.assess(arm,start,q,duration=duration,intervals=round(duration*100))
        row["selected"]=dict(candidate_sha256=best["candidate_sha256"],approach=result,
                             peak_speed_rad_s=1.875*travel/duration,
                             peak_acceleration_rad_s2=10*travel/(math.sqrt(3)*duration**2))
    archive=dict(schema="daedalus.inspection_postures.v1",source_sha256=SOURCE[1],aligned_source_sha256=prior.SOURCE[1],
                 target_base_m=aligned["target_base_m"],shared_duration_s=duration,cases=rows,
                 scope="Eight predetermined seeds per arm; independently screen all solver outputs. Select one qualifying endpoint per arm by largest signed ground gap, first seed breaks ties. Common clock never shorter than prior approach. Prescribed unloaded quintics with 100 Hz torque/box/ground checks; orientation, task continuation, collision between samples and hardware unverified.")
    return dict(archive,content_sha256=prior.aligned._digest(archive))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
