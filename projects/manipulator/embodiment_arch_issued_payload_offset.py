"""Fixed schedule and fixed task TCP with a displaced point payload in both rigid and beam models."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_issued_payload as parent

SOURCE = ("embodiment-arch-issued-payload-v1.json","9f3e9fde8b727046e697a45aacd574bf9c73e0cf4ff90aae6310f086e42eac93")
OFFSETS_MM = (-50, -25, 0, 25, 50)
dyn = parent.dyn


def run(arm, row, com, mass):
    knots = [np.asarray(s["retained_q_rad"]) for s in row["trial"]["rows"]]
    q, v = knots[0].copy(), np.zeros_like(knots[0])
    dt = row["duration_s"]
    ticks = dyn.base.command_times(dt)
    holds = dict(zip(ticks,ticks[1:]+[dt]))
    clock = sorted({*ticks,dt,*(i/800 for i in range(math.ceil(dt*800)))})
    props = dyn.structure.section(arm)
    rigidities = props["length_m"],props["ei_y_nm2"],props["ei_z_nm2"]
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    point = dyn.point
    beam = dyn.structure.structure.beam
    def acceleration(model, pos, vel, torque, density):
        pm,pg,pv = point.point_terms(model,pos,vel,mass,com)
        mat = point.mass_matrix(model,pos,density)+pm
        bias = point.coriolis_matrix(model,pos,vel,density)@vel+point.gravity_torques(model,pos,density)+pg+pv
        return np.linalg.solve(mat,torque-bias)

    peaks, commands, sites = {}, [], []
    max_residual, count = 0., 0
    applied = failure = None

    def sample(t,side,a):
        nonlocal count, max_residual
        load = dyn.structure.structure.wrench(arm,q,v,a,mass,com)
        residual = abs(load["projected_elbow_output_nm"]-applied[elbow])
        dist = beam.inertia.distributed.loads(arm,q,v,a,mass,com)
        for k in ("force_n","moment_nm"):
            if not np.allclose(dist["total_root_"+k],load["effective_"+k],rtol=0,atol=1e-10):
                raise ValueError("Point-load resultant mismatch")
        if not math.isfinite(residual) or residual > 1e-8:
            raise ValueError("Applied elbow torque differs from distributed root load")
        _, tip = beam.tip_response(*rigidities,dist)
        _, integrated = beam.tip_response(*rigidities,dist,quadrature=True)
        if not np.allclose(tip,integrated,rtol=0,atol=1e-16):
            raise ValueError("Tip quadrature mismatch")
        corners = beam.corners(arm.link("forearm"),dist["total_root_force_n"],dist["total_root_moment_nm"])
        data = dict(corner_stress_pa=list(corners.values()),peak_stress_pa=max(map(abs,corners.values())),
                    tip_local_m=tip.tolist(),tip_displacement_m=float(np.linalg.norm(tip)))
        for k in ("peak_stress_pa","tip_displacement_m"):
            if k not in peaks or data[k]>peaks[k][k]:
                peaks[k] = dict(time_s=t,side=side,**data)
        count += 1
        max_residual = max(max_residual,residual)

    for t,end in zip(clock,clock[1:]+[None]):
        if t == 0 or t == dt:
            i = int(t == dt)
            error = math.dist(forward_kinematics(arm,q).tool_position(),row["trial"]["rows"][i]["goal_m"])
            sites.append(dict(site=i,time_s=t,error_m=error,passes=error<=.001))
        if applied is not None and (t in holds or end is None):
            sample(t,"left",acceleration(arm,q,v,applied,2700.))
        if end is None:
            break
        if t in holds:
            qr,vr,_ = dyn.base.retime.policy.segments.quintic(*knots,t/dt,dt)
            ar = dyn.structure.slowing.shelf.position.position_acceleration(knots,dt,t,holds[t],vr)
            acc = ar+36*(qr-q)+12*(vr-v)
            pm,pg,pv = point.point_terms(arm,q,v,mass,com)
            req = dyn.base.fb.requested_torque(arm,q,v,acc)+pm@acc+pg+pv
            applied = np.clip(req,-10.,10.)
            commands.append(dict(time_s=t,requested_nm=req.tolist(),applied_nm=applied.tolist(),clipped=bool(np.any(req!=applied))))
        a = acceleration(arm,q,v,applied,2700.)
        sample(t,"right" if t in holds else "interior",a)
        h = end-t
        vmid = v+.5*h*a
        amid = acceleration(arm,q+.5*h*v,vmid,applied,2700.)
        q,v = q+h*vmid,v+h*amid
        if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
            failure = dict(time_s=end,status="nonfinite_or_travel_failure")
            break
    if len(sites)<2:
        sites.append(dict(site=1,time_s=dt,error_m=None,passes=None))
    result = dict(sites=sites,commands=commands,failure=failure,passes_all=all(s["passes"] is True for s in sites),
                  clipped_commands=sum(c["clipped"] for c in commands),peaks=peaks,structural_samples=count,
                  max_elbow_residual_nm=max_residual,peak_absolute_applied_nm=np.max(np.abs([c["applied_nm"] for c in commands]),axis=0).tolist(),
                  terminal_tcp_m=None,command_error_m=None,reference_joint_endpoint_fk_error_m=None)
    if failure is None:
        pos,vel = knots[0].copy(),np.zeros_like(q)
        torques = {c["time_s"]:np.array(c["applied_nm"]) for c in commands}
        for t,end in zip(clock,clock[1:]):
            if t in torques:
                applied = torques[t]
            pos,vel = point.fb.midpoint_step(arm,pos,vel,applied,end-t,plant_acceleration=acceleration)
        if not np.array_equal(pos,q) or not np.array_equal(vel,v):
            raise ValueError("Offset-load playback failed")
        final = forward_kinematics(arm,q).tool_position()
        result.update(terminal_tcp_m=final.tolist(),command_error_m=math.dist(final,row["command_target_m"]),
                      reference_joint_endpoint_fk_error_m=math.dist(final,forward_kinematics(arm,knots[-1]).tool_position()))
    return result


def study():
    grid = parent.prior.lineage.support.grid
    fixed = grid.fixed
    source = fixed.load(*SOURCE)
    baseline = fixed.load(*parent.SOURCE)
    route_file = grid.base.stock.SOURCE
    route = fixed.load(*route_file)
    if (source["sources"][parent.SOURCE[0]] != parent.SOURCE[1] or source["sources"][route_file[0]] != route_file[1] or
            any(source[k]!=baseline[k] for k in ("task","checkpoint_file_sha256","contract_sha256"))):
        raise ValueError("Broken source lineage")
    pairs = []
    for p,old in zip(source["pairs"],baseline["pairs"],strict=True):
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),p["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        if fixed.bc._digest(arm.model_dump(mode="json")) != p["design_sha256"] or p["design_sha256"] != old["design_sha256"]:
            raise ValueError("Changed arm")
        rows = []
        for s,r in zip(p["rows"],old["rows"],strict=True):
            if s["gate"] != r["gate"] or s["target_sha256"] != r["target_sha256"] or s["response_sha256"] != r["response_sha256"]:
                raise ValueError("Changed gate or target")
            item = dict(**{k:s[k] for k in ("name","goal_m","target_sha256","gate","response_sha256","duration_s")},scenarios=None)
            rows.append(item)
            if s["gate"] == "abstained":
                if s["scenarios"] is not None or r["trial"] is not None:
                    raise ValueError("Abstention contains command")
                continue
            if s["trial_sha256"] != fixed.bc._digest(r["trial"]) or s["duration_s"] != r["duration_s"]:
                raise ValueError("Changed expansion or schedule")
            item.update(trial_sha256=s["trial_sha256"],scenarios=[])
            controls = {x["payload_kg"]:x["execution"] for x in s["scenarios"]}
            for mass,offset in [(0.,0)] + [(.25,x) for x in OFFSETS_MM]:
                com = (offset/1000,0.,0.)
                execution = run(arm,r,com,mass) if r["duration_s"] is not None else None
                if offset == 0 and execution != controls[mass]:
                    raise ValueError("Origin replay differs from archived control")
                item["scenarios"].append(dict(payload_kg=mass,tool_local_com_m=com,execution=execution))
        pairs.append(dict(**{k:p[k] for k in ("pair_id","design_sha256","seed_sha256","forearm_change_m")},rows=rows))
    return dict(schema="daedalus.arch_issued_payload_offset.v1",sources=dict([SOURCE,parent.SOURCE,route_file]),
                task=source["task"],checkpoint_file_sha256=source["checkpoint_file_sha256"],contract_sha256=source["contract_sha256"],
                protocol=dict(**{k:v for k,v in source["protocol"].items() if k not in ("payloads_kg","tcp_local_com_m")},
                              point_mass_kg=.25,control_mass_kg=0.,tool_local_x_offsets_mm=OFFSETS_MM),
                pairs=pairs,scope="Fixed task TCP, original action knots and schedule. Offset locates only a point mass "
                "in the tool frame; no intrinsic payload inertia. Matched known COM in controller, rigid plant and "
                "effective distributed beam load. Gravity is base -Y. No attachment geometry, material allowable, "
                "collision, flexible dynamics, physical motor or hardware assessment.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
