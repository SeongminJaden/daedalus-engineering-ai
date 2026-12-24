"""Screen a straight joint connection to the first reflected-seed site, on both arms."""
import json
import numpy as np
from . import embodiment_detour_site_postures as postures

SOURCE=postures.ARCHIVE
SHA="944b88e320eebec01be4df383271cfec482a5de307170122f0f572abbf57fc4c"
ARCHIVE=SOURCE.with_name("embodiment-detour-site-connection-v1.json")
INTERVALS=32


def audit():
    short=postures.sites.short
    parent=short.loaded.replay.DYNAMICS.paired.bundle.pinned(SOURCE,SHA)
    short_arm,*_=short.sources()
    designs=[]
    for arm,d in zip((short.loaded.assembly(),short_arm),parent["designs"],strict=True):
        if short.loaded.digest(arm.model_dump(mode="json"))!=d["design_sha256"]:
            raise ValueError("Design mismatch")
        row=d["rows"][0]
        if row["goal_m"]!=[.453,.182,.025] or row["position_status"]!="reached":
            raise ValueError("Missing registered first endpoint")
        start,end=d["seed_q_rad"],row["q_rad"]
        measure=short.schedule.stock_evaluator(arm)
        props=short.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
        elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
        limits=d["limits"]
        samples=[]
        for i in range(INTERVALS+1):
            f=i/INTERVALS
            q=start if i==0 else end if i==INTERVALS else [(1-f)*a+f*b for a,b in zip(start,end,strict=True)]
            pairs=measure(dict(tick=i,q_rad=q))["pairs"]
            static=short.gravity.static_at(arm,props,elbow,np.array(q),parent["payload_kg"])
            checks=dict(joint_limits=arm.within_limits(q,tol=0.),holding=static["torque_nm"]<=limits["torque_cap_nm"],
                        stress=static["stress_pa"]<=limits["stress_limit_pa"],
                        displacement=static["displacement_m"]<=limits["displacement_limit_m"],
                        nonadjacent_stock=len(pairs)==10 and all(p["status"]=="positive_gap" for p in pairs))
            samples.append(dict(index=i,fraction=f,q_rad=q,pairs=pairs,static=static,checks=checks))
        if row["stock"]!=samples[-1]["pairs"] or row["static"]!=samples[-1]["static"]:
            raise ValueError("Endpoint stock or load differs from source")
        failures={k:[s["index"] for s in samples if not s["checks"][k]] for k in samples[0]["checks"]}
        designs.append(dict(design=d["design"],design_sha256=d["design_sha256"],episode_source_sha256=d["episode_source_sha256"],
                            target_id=row["target_id"],goal_m=row["goal_m"],numerical_ik_seed_rad=d["alternate_seed_q_rad"],
                            start_q_rad=start,end_q_rad=end,limits=limits,samples=samples,failed_indices=failures,
                            endpoint_pass=row["passes"],all_sampled_checks_pass=not any(failures.values())))
    return dict(schema="daedalus.detour_site_connection.v1",source_sha256=SHA,intervals=INTERVALS,payload_kg=parent["payload_kg"],
                target_dataset_sha256=parent["target_dataset_sha256"],episode_package_sha256=parent["episode_package_sha256"],
                designs=designs)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
