"""One thin-wall replay under the same active clamp as the archived 3 mm arm."""
import json

from . import embodiment_arch_cap_grid as grid

active=grid.active
digest=active.middle.digest


def verify(arm,control,route,cap_source):
    trial=route["policies"]["clone"]
    if (control["policy"]!="clone" or control["shape"]!="50x70x2" or control["design_sha256"]!=digest(arm.model_dump(mode="json"))
            or digest(control["run"])!=control["feedback_sha256"] or cap_source["reference_sha256"]!=digest(trial)
            or control["reference_sha256"]!=digest(trial) or cap_source["segment_s"]!=control["segment_s"]
            or route["record_id"]!=control["record_id"] or route["task_id"]!=cap_source["task_id"]):
        raise ValueError("Unmatched thin-wall control or reference")


def summarize(run,peaks,effort):
    return dict(sites=run["sites"],failure=run["failure"],clipped_commands=run["clipped_commands"],
                peak_request_nm=max(abs(x) for c in run["commands"] for x in c["requested_nm"]),
                peaks=peaks,effort=effort,run_sha256=digest(run))


def study():
    load=active.prior.base.retime.policy.segments.load
    src=load(*grid.SOURCE)
    origin=load(*active.dyn.SOURCE)
    route,=(r for r in origin["references"] if r["record_id"]==src["record_id"])
    control,=(c for c in origin["runs"] if c["record_id"]==src["record_id"] and c["policy"]=="clone" and c["shape"]=="50x70x2")
    arm=active.prior.arms()[1]
    verify(arm,control,route,src)
    if src["checkpoint_sha256"]!=origin["checkpoint_sha256"] or src["seed_sha256"]!=digest(origin["protocol"]["ik"]["seed_rad"]):
        raise ValueError("Policy or seed mismatch")
    dt=src["segment_s"]
    run=active.replay(arm,route["policies"]["clone"],dt,3.)
    old=control["run"]
    joints=[j.name for j in arm.actuated_joints()]
    if ([c["time_s"] for c in run["commands"]]!=[c["time_s"] for c in old["commands"]]
            or run["commands"][0]["requested_nm"]!=old["commands"][0]["requested_nm"]):
        raise ValueError("Unpaired clock or initial request")
    cases=[dict(wall_mm=2,cap_nm=10,design_sha256=control["design_sha256"],
                **summarize(old,control["structural"]["peaks"],active.middle.duty.requirements(old,3*dt,joints))),
           dict(wall_mm=2,cap_nm=3,design_sha256=control["design_sha256"],
                **summarize(run,run["peaks"],active.middle.duty.requirements(run,3*dt,joints))),
           dict(wall_mm=3,cap_nm=3,design_sha256=src["baseline"]["design_sha256"],
                **summarize(src["run"],src["run"]["peaks"],src["effort"]))]
    return dict(schema="daedalus.arch_cap_wall_pair.v1",sources=dict([grid.SOURCE,active.dyn.SOURCE]),
                **{k:src[k] for k in ("checkpoint_sha256","seed_sha256","policy","task_id","record_id","origin_m",
                                      "reference_sha256","segment_s","plant_hz","control_hz","payload_kg","gains","split")},
                cases=cases,new_run=run,scope="One synthetic arch translation at one plant rate. Wall-specific matched rigid "
                      "models. Root stress and forearm-tip deflection are sampled demands only.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
