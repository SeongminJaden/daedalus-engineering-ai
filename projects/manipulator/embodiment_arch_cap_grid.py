"""Three preregistered active clamp replays bracketed by archived 3 and 10 Nm controls."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_arch_cap_replay as active

SOURCE=("embodiment-arch-cap-replay-v1.json","7ffbf18590699f7902ee7f70b3f2a61b0c370c2bc89648c59db89ced66c8aa08")
CAPS=(3.1,3.2,3.3)


def simulate(job):
    trial,dt,cap,design=job
    arm=active.dyn.arch.wall.section_arm(active.prior.arms()[0],(50,70,3))
    if active.middle.digest(arm.model_dump(mode="json"))!=design or cap not in CAPS:
        raise ValueError("Unexpected plant or new cap")
    run=active.replay(arm,trial,dt,cap)
    return run,active.middle.duty.requirements(run,3*dt,[j.name for j in arm.actuated_joints()])


def study():
    load=active.prior.base.retime.policy.segments.load
    src=load(*SOURCE)
    parent=load(*active.SOURCE)
    refs=load(*active.dyn.SOURCE)
    group,=(g for g in parent["results"] if g["policy"]=="clone")
    route,=(r for r in refs["references"] if r["record_id"]==src["record_id"])
    trial=route["policies"]["clone"]
    high,low=group["new_run"],src["run"]
    digest=active.middle.digest
    if (digest(high)!=src["baseline"]["run_sha256"] or digest(low)!=src["run_sha256"]
            or digest(trial)!=src["reference_sha256"] or src["checkpoint_sha256"]!=refs["checkpoint_sha256"]
            or group["segment_s"]!=src["segment_s"]):
        raise ValueError("Unpaired controls, reference, checkpoint or clock")
    jobs=[(trial,src["segment_s"],cap,src["baseline"]["design_sha256"]) for cap in CAPS]
    with ProcessPoolExecutor(max_workers=2) as pool:
        fresh=list(pool.map(simulate,jobs))
    cases=[]
    for cap,(run,effort) in zip((3.,*CAPS,10.),[(low,src["effort"]),*fresh,(high,src["baseline"]["effort"])],strict=True):
        if run["commands"][0]["requested_nm"]!=high["commands"][0]["requested_nm"]:
            raise ValueError("Initial command changed")
        cases.append(dict(cap_nm=cap,source="new" if cap in CAPS else "archived",run_sha256=digest(run),run=run,effort=effort))
    return dict(schema="daedalus.arch_cap_grid.v1",sources={**src["sources"],SOURCE[0]:SOURCE[1]},
                **{k:src[k] for k in ("seed_sha256","checkpoint_sha256","gains","control_hz","plant_hz","payload_kg",
                    "record_id","task_id","origin_m","split","policy","segment_s","reference_sha256")},
                design_sha256=src["baseline"]["design_sha256"],cases=cases,
                scope="Three additional symmetric caps on one synthetic route. State-dependent feedback; "
                      "sampled grid only, no continuous threshold or hardware rating.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
