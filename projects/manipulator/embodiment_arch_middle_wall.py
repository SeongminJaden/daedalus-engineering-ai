"""Matched 3 mm wall replay against frozen 800 Hz arch endpoint evidence."""
import json

from . import embodiment_arch_drive_duty as duty

prior = duty.refine.prior
digest = prior.bc._digest
SOURCE = duty.refine.SOURCE


def motion(path):
    return [[r[k] for k in ("goal_m","command_m","retained_q_rad","passes")] for r in path["rows"]]


def paired(cases,adapted):
    endpoints=sorted((c for c in cases if c["adapted"]==adapted),key=lambda c:c["wall_mm"])
    if ([c["wall_mm"] for c in endpoints]!=[2,4] or any(digest(c["path"])!=c["path_sha256"] for c in endpoints)
            or motion(endpoints[0]["path"])!=motion(endpoints[1]["path"])):
        raise ValueError("Endpoint reference mismatch")
    return endpoints


def study():
    src=prior.base.retime.policy.segments.load(*SOURCE)
    base=prior.arms()[0]
    arm=prior.dyn.arch.wall.section_arm(base,(50,70,3))
    joints=[j.name for j in arm.actuated_joints()]
    dt=src["segment_s"]
    groups=[]
    for adapted in (False,True):
        thin,thick=paired(src["cases"],adapted)
        trial=thick["path"]
        fresh=prior.dyn.simulate(arm,trial,dt,0.) if trial["all_pass"] else None
        rows=[]
        for wall,design,run in ((2,thin["design_sha256"],thin["run"]),(3,digest(arm.model_dump(mode="json")),fresh),
                                (4,thick["design_sha256"],thick["run"])):
            if run and [s["time_s"] for s in run["sites"]]!=[i*dt for i in range(4)]:
                raise ValueError("Deadline mismatch")
            rows.append(dict(wall_mm=wall,design_sha256=design,run_sha256=digest(run),
                             effort=duty.requirements(run,3*dt,joints) if run else None,
                             sites=run["sites"] if run else None,peaks=run["peaks"] if run else None,
                             failure=run["failure"] if run else "missing_waypoint"))
        groups.append(dict(adapted=adapted,motion_sha256=digest(motion(trial)),
                           source_path_sha256=[thin["path_sha256"],thick["path_sha256"]],
                           cases=rows,middle_wall_run=fresh))
    return dict(schema="daedalus.arch_middle_wall.v1",source_sha256=SOURCE[1],
                **{k:src[k] for k in ("task_id","record_id","origin_m","fit_sha256","checkpoint_sha256","seed_sha256",
                                      "adapter_contract_sha256","segment_s","protocol","split")},
                groups=groups,scope="One previously evaluated synthetic arch. Identical joint knots/clock, matched plant "
                    "and controller dynamics, zero payload. Endpoint controls reused. Single 800 Hz middle-wall result; "
                    "sampled beam response without structural allowables, contact or hardware assessment.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
