"""Two frozen-clone arch origins, exact nominal witnesses and section-only dimension corners."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_wall_origins as paired
from . import embodiment_cartesian_shelf_shape_tolerance as corner

prior=paired.middle.prior
digest=paired.middle.digest
METRICS=("peak_stress_pa","tip_displacement_m")


def verify(peaks, archived):
    for key in METRICS:
        p,a=peaks[key],archived[key]
        if (p["time_s"]!=a["time_s"] or p["side"]!=a["side"] or
                not math.isclose(p[key],a[key],rel_tol=1e-12,abs_tol=0)):
            raise ValueError("Peak value, time or side mismatch")


def reconstruct(arm,trial,run,dt):
    rows=trial["rows"]
    knots=[np.array(r["retained_q_rad"]) for r in rows]
    q,v=knots[0].copy(),np.zeros_like(knots[0])
    deadlines={s["time_s"]:s for s in run["sites"]}
    end=max(deadlines)
    commands={c["time_s"]:c for c in run["commands"]}
    times=prior.base.command_times(end)
    if times!=list(commands) or run["failure"] or list(deadlines)!=[i*dt for i in range(len(rows))]:
        raise ValueError("Unexpected source clock or termination")
    holds=dict(zip(times,times[1:]+[end]))
    clock=sorted(set(times)|set(deadlines)|{i/800 for i in range(math.ceil(end*800))})
    solve=partial(prior.dyn.point.acceleration,delta=0.,payload_kg=0.)
    props=prior.dyn.structure.section(arm)
    beam=(props["length_m"],props["ei_y_nm2"],props["ei_z_nm2"])
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    applied=None
    peaks={}
    def sample(t,side,a):
        data,_=prior.dyn.structure.response(arm,beam,elbow,q,v,a,applied)
        for k in METRICS:
            if k not in peaks or data[k]>peaks[k][k]:
                peaks[k]=dict(time_s=t,side=side,q_rad=q.tolist(),qd_rad_s=v.tolist(),qdd_rad_s2=a.tolist(),
                              applied_nm=applied.tolist(),**data)
    for t,t1 in zip(clock,clock[1:]+[None]):
        if t in deadlines:
            site=deadlines[t]
            error=math.dist(forward_kinematics(arm,q).tool_position(),rows[site["site"]]["goal_m"])
            if abs(error-site["error_m"])>1e-12:
                raise ValueError("Deadline replay mismatch")
        if applied is not None and (t in commands or t1 is None):
            sample(t,"left",solve(arm,q,v,applied,2700.))
        if t1 is None:
            break
        if t in commands:
            i=min(int(t/dt),len(knots)-2)
            qr,vr,_=prior.base.retime.policy.segments.quintic(knots[i],knots[i+1],(t-i*dt)/dt,dt)
            ar=prior.dyn.structure.slowing.shelf.position.position_acceleration(knots,dt,t,holds[t],vr)
            requested=prior.dyn.torque(arm,q,v,ar+36*(qr-q)+12*(vr-v),0.)
            applied=np.array(commands[t]["applied_nm"])
            if not np.array_equal(requested,commands[t]["requested_nm"]) or not np.array_equal(applied,np.clip(requested,-10,10)):
                raise ValueError("Frozen command mismatch")
        a=solve(arm,q,v,applied,2700.)
        sample(t,"right" if t in commands else "interior",a)
        h=t1-t
        vmid=v+.5*h*a
        amid=solve(arm,q+.5*h*v,vmid,applied,2700.)
        q,v=q+h*vmid,v+h*amid
    verify(peaks,run["peaks"])
    return peaks


def evaluate(job):
    route,thin,group,run,dt=job
    ref=prior.arms()[0]
    cases=[]
    for thickness in (2,3):
        case,=(r for r in group["cases"] if r["wall_mm"]==thickness)
        arm,section=corner.properties(ref,(50,70,thickness))
        if section["design_sha256"]!=case["design_sha256"]:
            raise ValueError("Geometry mismatch")
        if thickness==2:
            peaks=thin["structural"]["peaks"]
        else:
            if digest(run)!=case["run_sha256"]:
                raise ValueError("Run mismatch")
            peaks=reconstruct(arm,route["policies"]["clone"],run,dt)
        verify(peaks,case["peaks"])
        loads=[corner.frozen_load(arm,peaks[k]) for k in METRICS]
        nominal=corner.response(arm,section,*loads)
        if not all(math.isclose(nominal[m],peaks[k][k],rel_tol=1e-12) for m,k in zip(corner.METRICS,METRICS)):
            raise ValueError("Nominal corner model mismatch")
        corners=[]
        for offset in corner.OFFSETS:
            dims=tuple(v+d for v,d in zip((50,70,thickness),offset))
            changed,s=corner.properties(ref,dims)
            corners.append(dict(offset_mm=offset,dimensions_mm=dims,mass_kg=s["mass_kg"],design_sha256=s["design_sha256"],
                                **corner.response(changed,s,*loads)))
        cases.append(dict(wall_mm=thickness,design_sha256=case["design_sha256"],run_sha256=case["run_sha256"],peaks=peaks,
                          load_sha256=[digest(x) for x in loads],nominal=nominal,corners=corners))
    return dict(origin_m=route["target_base_m"][0],task_id=route["task_id"],record_id=route["record_id"],
                reference_sha256=thin["reference_sha256"],segment_s=dt,cases=cases)


def study():
    load=prior.base.retime.policy.segments.load
    first,second=[load(*s) for s in paired.SOURCES]
    orig=load(*prior.dyn.SOURCE)
    identity=paired.compare(first,second)
    groups=[next(g for g in first["groups"] if not g["adapted"]),next(g for g in second["results"] if g["policy"]=="clone")]
    jobs=[]
    for meta,g,run in zip(identity["groups"],groups,(groups[0]["middle_wall_run"],groups[1]["new_run"])):
        route,=(r for r in orig["references"] if r["record_id"]==meta["record_id"])
        thin,=(c for c in orig["runs"] if c["record_id"]==route["record_id"] and c["shape"]=="50x70x2" and c["policy"]=="clone")
        if thin["reference_sha256"]!=digest(route["policies"]["clone"]) or thin["segment_s"]!=meta["segment_s"]:
            raise ValueError("Reference mismatch")
        jobs.append((route,thin,g,run,meta["segment_s"]))
    with ProcessPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(evaluate,jobs))
    return dict(schema="daedalus.arch_wall_corners.v1",sources=dict([*paired.SOURCES,prior.dyn.SOURCE]),policy="frozen_clone",
                checkpoint_sha256=identity["checkpoint_sha256"],seed_sha256=identity["seed_sha256"],split="held_out",plant_hz=800,
                dimension_order=["width","height","wall"],offset_units="mm",groups=results,
                scope="Separate nominal stress and deflection peak loads fixed at each origin and wall. Corners change "
                      "section properties only. No corner dynamics, peak relocation, manufacturing distribution or strength allowable.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
