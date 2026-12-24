"""One joint-linear positional connection between two independently archived nominal-arm poses."""
import json

import numpy as np
from . import embodiment_shelf_clone_start_roster as roster

SHA = "a08d7f3b4f24bfcb57cf04946d9d18c6dfea6a89fc1af94990551608a746c3b3"
GRAVITY = roster.ARCHIVE.with_name("embodiment-detour-loaded-gravity-v1.json")
GRAVITY_SHA = "1bdfe34168a0e02d5b114a5e7f9b63b3119fd5813265b82dec114807e4269c31"
ARCHIVE = roster.ARCHIVE.with_name("embodiment-shelf-clone-preparation-v1.json")
INTERVALS = 32


def checks(arm,q,load,pairs,caps):
    return dict(travel=bool(arm.within_limits(q,tol=0.)),holding=load["torque_nm"]<=caps["torque_cap_nm"],
                stress=load["stress_pa"]<=caps["stress_limit_pa"],displacement=load["displacement_m"]<=caps["displacement_limit_m"],
                stock=len(pairs)==10 and all(p["status"]=="positive_gap" for p in pairs))


def audit():
    seq=roster.prior.sequence
    pin=roster.prior.first.source.prior.bundle.pinned
    task=pin(roster.ARCHIVE,SHA)
    gravity=pin(GRAVITY,GRAVITY_SHA)
    src=seq.sites.short.gravity
    trace=pin(src.SOURCE,src.SHA)
    arm=seq.loaded.assembly()
    design=seq.loaded.digest(arm.model_dump(mode="json"))
    caps=task["limits"]
    if (gravity["source_sha256"]!=src.SHA or any(x!=design for x in (trace["design_sha256"],gravity["design_sha256"],
            task["nominal_design_sha256"])) or trace["payload_kg"]!=task["payload_kg"] or gravity["tcp_offset_m"]!=[0.]*3
            or gravity["payloads_kg"]!=[0.,task["payload_kg"]] or gravity["limits"]!={k:caps[p] for k,p in
            zip(src.KEYS,("torque_cap_nm","stress_limit_pa","displacement_limit_m"))}):
        raise ValueError("Unmatched trace, design, section, load or limits")
    endpoint,=[r for r in task["rows"] if r["name"]==task["selected"] and r["passes"]]
    stage={s["stage"]:s for s in trace["stages"]}
    rejected=[]
    for s in sorted(gravity["rows"],key=lambda r:r["tick"]):
        name,tick=s["source_rows"][0]
        state=stage[name]["run"]["trace"][tick]
        stock=stage[name]["stock"][tick]
        if (s["q_rad"]!=state["q_rad"] or stock["hold_tick"]!=tick or state["tick"]!=tick
                or s["pose_sha256"]!=seq.loaded.digest([design,state["q_rad"]])):
            raise ValueError("Unmatched archived starting pose")
        verdict=checks(arm,s["q_rad"],s["loaded"],stock["pairs"],caps)
        if all(verdict.values()):
            break
        rejected.append(dict(tick=s["tick"],failed=[k for k,v in verdict.items() if not v]))
    else:
        raise ValueError("No registered posture in the separate trace passes static screens")
    start=np.array(s["q_rad"])
    end=np.array(endpoint["ik"]["retarget_q_rad"])
    measure=seq.sites.short.schedule.stock_evaluator(arm)
    section=seq.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    rows=[]
    for i in range(INTERVALS+1):
        f=i/INTERVALS
        q=(1-f)*start+f*end
        pairs=measure(dict(tick=i,q_rad=q.tolist()))["pairs"]
        load=src.static_at(arm,section,elbow,q,task["payload_kg"])
        flags=checks(arm,q,load,pairs,caps)
        near=min(pairs,key=lambda p:p["distance_mm"])
        rows.append(dict(index=i,fraction=f,q_rad=q.tolist(),load=load,checks=flags,passes=all(flags.values()),
                         min_gap_mm=near["distance_mm"],limiting_pair=near["pair"],stock_sha256=seq.loaded.digest(pairs),
                         failed_pairs=[p for p in pairs if p["status"]!="positive_gap"]))
    for row,metrics,pairs in ((rows[0],s["loaded"],stock["pairs"]),(rows[-1],endpoint["static"],endpoint["stock"])):
        if row["load"]!=metrics or row["stock_sha256"]!=seq.loaded.digest(pairs):
            raise ValueError("Endpoint load or CAD parity failed")
    return dict(schema="daedalus.shelf_clone_preparation.v1",sources={roster.ARCHIVE.name:SHA,GRAVITY.name:GRAVITY_SHA,
                src.SOURCE.name:src.SHA},design_sha256=design,payload_kg=task["payload_kg"],limits=caps,
                source_task_id=task["source_task_id"],policy_sha256=task["policy_sha256"],original_sequence_pass=task["original_sequence_pass"],
                start=dict(stage=name,tick=tick,global_tick=s["tick"],pose_sha256=s["pose_sha256"],recorded_qd_rad_s=state["qd_rad_s"],
                    selection="earliest archived detour posture satisfying all stationary and stock checks",rejected_earlier=rejected),
                end=dict(name=endpoint["name"],pose_sha256=endpoint["pose_sha256"]),intervals=INTERVALS,rows=rows,
                all_samples_pass=all(r["passes"] for r in rows),failed_indices=[r["index"] for r in rows if not r["passes"]],
                physical_start_at_rest_verified=False,dynamic_replay=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
