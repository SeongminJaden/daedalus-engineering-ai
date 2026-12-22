"""Source-matched, task-level cross-family summary of 3 mm frozen clone runs."""
import json
from . import embodiment_arch_wall_origins as paired

SHELF=("embodiment-cartesian-shelf-wall-v1.json","352b7e694e5a5a2a788fe81fb55fb72a27c02064cb50b839cc1997b5c7443261")


def compare(first,second,shelf):
    p=first["protocol"]
    config=(40,800,36,12,0)
    if ((p["control_hz"],p["plant_hz"],p["kp"],p["kd"],p["payload_kg"])!=config
            or (second["control_hz"],second["plant_hz"],*second["gains"],second["payload_kg"])!=config
            or (shelf["control_hz"],800,shelf["kp"],shelf["kd"],shelf["payload_kg"])!=config
            or shelf["phase"]!=0 or shelf["multiplier"]!=2 or shelf["policy"]!="clone"
            or p["goal_tolerance_m"]!=.001 or p["torque_limit_nm"]!=10
            or len({d["checkpoint_sha256"] for d in (first,second,shelf)})!=1
            or any(d["split"]!="held_out" for d in (first,second,shelf))):
        raise ValueError("Policy, protocol or split mismatch")
    wall,=(w for w in shelf["walls"] if w["wall_mm"]==3)
    sr,=(r for r in wall["runs"] if r["plant_hz"]==800)
    g1,=(g for g in first["groups"] if g["adapted"] is False)
    g2,=(g for g in second["results"] if g["policy"]=="clone")
    def row(src,family,run,dt,ref,feedback,peak,rms):
        sites=run["sites"]
        if any(s["time_s"]!=dt*i or (s["error_m"] is not None and s["passes"]!=(s["error_m"]<=.001))
               for i,s in enumerate(sites)):
            raise ValueError("Changed deadline or scoring rule")
        return dict(family=family,task_id=src["task_id"],record_id=src["record_id"],origin_m=src.get("origin_m"),
                    segment_s=dt,reference_sha256=ref,feedback_sha256=feedback,sites=sites,passes_all=run["passes_all"],
                    passing_post_start=sum(s["passes"] is True for s in sites[1:]),scheduled_post_start=len(sites)-1,
                    failure=run["failure"],clipped_commands=run["clipped_commands"],peak_requested_nm=peak,
                    joint_rms_nm=rms,peaks=run["peaks"])
    rows=[]
    for src,g,run,dt,ref in ((first,g1,g1["middle_wall_run"],first["segment_s"],g1["motion_sha256"]),
                             (second,g2,g2["new_run"],g2["segment_s"],g2["reference_sha256"])):
        c,=(c for c in g["cases"] if c["wall_mm"]==3)
        if c["design_sha256"]!=wall["design_sha256"] or paired.middle.digest(run)!=c["run_sha256"]:
            raise ValueError("Design or run identity mismatch")
        peak=max(abs(x) for t in run["commands"] for x in t["requested_nm"])
        rows.append(row(src,"arch",run,dt,ref,c["run_sha256"],peak,
                        {j["joint"]:j["rms_nm"] for j in c["effort"]["joints"]}))
    rows.append(row(shelf,"shelf_lift",sr,shelf["segment_s"],shelf["reference_sha256"],sr["feedback_sha256"],
                    sr["peak_requested_nm"],None))
    return dict(schema="daedalus.arch_shelf_wall.v1",sources=dict([*paired.SOURCES,SHELF]),split="held_out",
                checkpoint_sha256=shelf["checkpoint_sha256"],design_sha256=wall["design_sha256"],control_hz=40,plant_hz=800,
                gains=[36,12],payload_kg=0,goal_tolerance_m=.001,clamp_nm=10,policy="frozen_clone",tasks=rows,
                scope="Three reused synthetic tasks from two families. Matched zero-phase position-targeted feedforward, "
                      "individual 2x torque-bound segment durations, no aggregation across differing route lengths. "
                      "Shelf archive has peak requested torque but lacks the complete 3 mm command history for RMS. "
                      "Sampled structural estimates without allowables.")


def study():
    load=paired.middle.prior.base.retime.policy.segments.load
    return compare(*(load(*s) for s in (*paired.SOURCES,SHELF)))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
