"""Four fixed joint-space via postures on the short-arm independent-site approach."""
import json
import numpy as np
from . import embodiment_detour_site_connection as direct

SOURCE=direct.ARCHIVE
SHA="7ca0eb12c439ceaa9f0636f2f63b95bf03c863a14a662c2f80a820ebf37d28e8"
ARCHIVE=SOURCE.with_name("embodiment-detour-site-via-v1.json")
OFFSETS={
    "shoulder_minus_elbow_plus":[0.,-.35,.70,0.,0.,0.],
    "shoulder_plus_elbow_minus":[0.,.35,-.70,0.,0.,0.],
    "wrist_fold_half":[0.,0.,0.,0.,-.50,0.],
    "wrist_fold_one":[0.,0.,0.,0.,-1.,0.],
}


def audit():
    short=direct.postures.sites.short
    pinned=short.loaded.replay.DYNAMICS.paired.bundle.pinned
    base=pinned(SOURCE,SHA)
    d,=[r for r in base["designs"] if r["design"]=="short"]
    arm,*_=short.sources()
    samples=d["samples"]
    peak=max(samples,key=lambda s:s["static"]["torque_nm"])
    at=peak["index"]
    if (short.loaded.digest(arm.model_dump(mode="json"))!=d["design_sha256"] or at!=12 or len(samples)!=33
        or base["payload_kg"]!=.125 or d["goal_m"]!=[.453,.182,.025]):
        raise ValueError("Direct route or governing pose mismatch")
    measure=short.schedule.stock_evaluator(arm)
    props=short.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    limits=d["limits"]
    cases=[]
    for name,offset in OFFSETS.items():
        via=(np.array(peak["q_rad"])+offset).tolist()
        rows=[]
        for i in range(33):
            if i in (0,32):
                rows.append(samples[i])
                continue
            a,b,u=(d["start_q_rad"],via,i/at) if i<=at else (via,d["end_q_rad"],(i-at)/(32-at))
            q=[(1-u)*x+u*y for x,y in zip(a,b,strict=True)]
            pairs=measure(dict(tick=i,q_rad=q))["pairs"]
            load=short.gravity.static_at(arm,props,elbow,np.array(q),base["payload_kg"])
            checks=dict(joint_limits=arm.within_limits(q,tol=0.),holding=load["torque_nm"]<=limits["torque_cap_nm"],
                        stress=load["stress_pa"]<=limits["stress_limit_pa"],displacement=load["displacement_m"]<=limits["displacement_limit_m"],
                        nonadjacent_stock=len(pairs)==10 and all(p["status"]=="positive_gap" for p in pairs))
            rows.append(dict(index=i,fraction=i/32,q_rad=q,pairs=pairs,static=load,checks=checks))
        failures={k:[r["index"] for r in rows if not r["checks"][k]] for k in rows[0]["checks"]}
        cases.append(dict(name=name,offset_rad=offset,via_q_rad=via,samples=rows,failed_indices=failures,
                          all_sampled_checks_pass=not any(failures.values())))
    return dict(schema="daedalus.detour_site_via.v1",source_sha256=SHA,via_index=at,sample_intervals=32,
                **{k:base[k] for k in ("episode_package_sha256","target_dataset_sha256","payload_kg")},
                **{k:d[k] for k in ("design_sha256","target_id","goal_m","start_q_rad","end_q_rad","limits")},
                direct_failed_indices=d["failed_indices"],direct_peak_holding_nm=peak["static"]["torque_nm"],cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
