"""Closed-loop 3 Nm output clamp at the second archived 3 mm arch origin."""
import json
import math
from functools import partial

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_wall_origins as paired

middle=paired.middle
prior=middle.prior
dyn=prior.dyn
SOURCE=paired.SOURCES[1]


def replay(arm,trial,dt,cap):
    knots=[np.array(r["retained_q_rad"]) for r in trial["rows"]]
    q=knots[0].copy()
    v=np.zeros_like(q)
    goals={i*dt:i for i in range(len(knots))}
    finish=max(goals)
    times=prior.base.command_times(finish)
    holds=dict(zip(times,times[1:]+[finish]))
    clock=sorted(set(goals)|set(times)|{i/800 for i in range(math.ceil(finish*800))})
    solve=partial(dyn.point.acceleration,delta=0.,payload_kg=0.)
    section=dyn.structure.section(arm)
    beam=tuple(section[k] for k in ("length_m","ei_y_nm2","ei_z_nm2"))
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    peaks,commands,sites={},[],[]
    applied=failure=None
    samples=0
    def sample(t,side,a):
        nonlocal samples
        result,_=dyn.structure.response(arm,beam,elbow,q,v,a,applied)
        samples+=1
        for k in ("peak_stress_pa","tip_displacement_m"):
            if k not in peaks or result[k]>peaks[k][k]:
                peaks[k]=dict(time_s=t,side=side,**result)
    for t,end in zip(clock,clock[1:]+[None]):
        if t in goals:
            i=goals[t]
            e=math.dist(forward_kinematics(arm,q).tool_position(),trial["rows"][i]["goal_m"])
            sites.append(dict(site=i,time_s=t,error_m=e,passes=e<=.001))
        if applied is not None and (t in holds or end is None):
            sample(t,"left",solve(arm,q,v,applied,2700.))
        if end is None:
            break
        if t in holds:
            i=min(int(t/dt),len(knots)-2)
            qr,vr,_=prior.base.retime.policy.segments.quintic(knots[i],knots[i+1],(t-i*dt)/dt,dt)
            ar=dyn.structure.slowing.shelf.position.position_acceleration(knots,dt,t,holds[t],vr)
            requested=dyn.torque(arm,q,v,ar+36*(qr-q)+12*(vr-v),0.)
            applied=np.clip(requested,-cap,cap)
            commands.append(dict(time_s=t,requested_nm=requested.tolist(),applied_nm=applied.tolist(),
                                 clipped=bool(np.any(applied!=requested))))
        a=solve(arm,q,v,applied,2700.)
        sample(t,"right" if t in holds else "interior",a)
        h=end-t
        vmid=v+.5*h*a
        amid=solve(arm,q+.5*h*v,vmid,applied,2700.)
        q,v=q+h*vmid,v+h*amid
        if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
            failure=dict(time_s=end,status="nonfinite_or_travel_failure")
            break
    sites.extend(dict(site=i,time_s=i*dt,error_m=None,passes=None) for i in range(len(sites),len(knots)))
    return dict(commands=commands,sites=sites,peaks=peaks,failure=failure,structural_samples=samples,
                clipped_commands=sum(c["clipped"] for c in commands),passes_all=all(s["passes"] is True for s in sites))


def study():
    load=prior.base.retime.policy.segments.load
    parent,refs=load(*SOURCE),load(*dyn.SOURCE)
    route,=(r for r in refs["references"] if r["record_id"]==parent["record_id"])
    group,=(g for g in parent["results"] if g["policy"]=="clone")
    base,=(c for c in group["cases"] if c["wall_mm"]==3)
    arm=dyn.arch.wall.section_arm(prior.arms()[0],(50,70,3))
    trial=route["policies"]["clone"]
    baseline=group["new_run"]
    dt=group["segment_s"]
    if (route["target_base_m"][0]!=[.45,.2,.03] or parent["checkpoint_sha256"]!=refs["checkpoint_sha256"]
            or middle.digest(arm.model_dump(mode="json"))!=base["design_sha256"]
            or middle.digest(trial)!=group["reference_sha256"] or middle.digest(baseline)!=base["run_sha256"]):
        raise ValueError("Unmatched design, checkpoint, route or baseline")
    run=replay(arm,trial,dt,3.)
    first=next((i for i,c in enumerate(run["commands"]) if c["clipped"]),None)
    if first is None or (run["commands"][:first]!=baseline["commands"][:first]
            or run["commands"][first]["requested_nm"]!=baseline["commands"][first]["requested_nm"]):
        raise ValueError("Unverified first intervention")
    return dict(schema="daedalus.arch_cap_replay.v1",sources=dict([SOURCE,dyn.SOURCE]),policy="frozen_clone",
                **{k:parent[k] for k in ("record_id","task_id","checkpoint_sha256","seed_sha256","origin_m","split",
                                        "payload_kg","gains","control_hz","plant_hz")},
                applied_cap_nm=3,baseline_cap_nm=10,baseline=base,segment_s=dt,reference_sha256=group["reference_sha256"],
                first_clipped_command=first,run_sha256=middle.digest(run),run=run,
                effort=middle.duty.requirements(run,3*dt,[j.name for j in arm.actuated_joints()]),
                scope="One idealized simulation. Symmetric software output clamp, held until next 40 Hz command; "
                      "reference knots fixed, feedback recomputed from current state. Sampled instantaneous beam loads.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
