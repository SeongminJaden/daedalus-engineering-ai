"""Full 192 Hz rigid-load and instantaneous beam screen for the revised detours."""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np
from core.assembly import position_jacobian
from core.materials import get_material
from . import embodiment_behavior_clone_detour_response as beam
from . import embodiment_behavior_clone_detour_proportional as gain

replay=beam.inertia.replay
fb=replay.fb
SOURCES={
    "outbound":replay.SOURCES["outbound"],
    "first_hold":gain.prior.revised.SOURCE,
    "inbound":gain.prior.SOURCE,
    "destination":("embodiment-behavior-clone-detour-proportional-v1.json",
                   "acac3472567dd48123a2a387a70eee0e44e2a57f3958a8aa43b83be6ae5be818"),
}


def run(wall):
    name=f"{wall}mm"
    records={}
    for stage,source in SOURCES.items():
        doc=fb.dynamics.load(*source)
        if stage in ("outbound","inbound") and doc["payload_kg"]!=.25:
            raise ValueError("Changed nominal payload")
        records[stage]=doc["trials" if stage=="destination" else "cases"][name]
    return reconstruct(wall,records,.25)


def reconstruct(wall,records,payload_kg):
    name=f"{wall}mm"
    if tuple(records)!=("outbound","first_hold","inbound","destination") or not np.isfinite(payload_kg) or payload_kg<0:
        raise ValueError("Incomplete route or invalid payload")
    base=replay.structural.beam.split.model.source.matched.inputs()[-2]
    arm=replay.structural.beam.section_arm(base,(50,70,wall))
    identity=fb.bc._digest(arm.model_dump(mode="json"))
    if identity!=fb.dynamics.load(*replay.structural.destination.hold.SOURCE)["cases"][name]["plant_sha256"]:
        raise ValueError("Unverified plant")
    delta=replay.access.loaded.model.yaw_delta(arm.link("base_column"),2700.)
    link=arm.link("forearm")
    modulus=get_material(link.genome.material_id).axial_modulus_pa()
    section=link.genome.section_properties()
    stiffness=(link.length_m,modulus*section.i_y_m4,modulus*section.i_x_m4)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    trace=[]
    stages={}
    prior=None
    max_projection_error=0.
    for stage,row in records.items():
        motion=stage in ("outbound","inbound")
        if motion:
            if row["status"]!="complete":
                raise ValueError("Incomplete motion")
            torques=row["applied_commands_nm"]
            qs=row["motion"]["control_tick_q_rad"]
            speeds=[p["speed_m_s"] for p in row["motion"]["trace"]]
            arrival=row["arrival"]
        else:
            if not row["release_eligible"]:
                raise ValueError("Missing qualifying hold")
            torques=[c["applied_nm"] for c in row["commands"]]
            qs=[p["q_rad"] for p in row["poses"]]
            speeds=[p["tcp_speed_m_s"] for p in row["poses"]]
            arrival=row["release_state"]
        initial=row["initial_state"]
        if prior is not None and any(initial[k]!=prior[k] for k in ("q_rad","v_rad_s")):
            raise ValueError("Discontinuous stage")
        q,v=(np.array(initial[k]) for k in ("q_rad","v_rad_s"))
        start=len(trace)
        if len(qs)!=len(torques)+1 or len(speeds)!=len(qs):
            raise ValueError("Incomplete control history")
        for tick in range(len(qs)):
            if q.tolist()!=qs[tick] or abs(np.linalg.norm(position_jacobian(arm,q)@v)-speeds[tick])>1e-12:
                raise ValueError("Reconstructed control boundary mismatch")
            if not motion and v.tolist()!=row["poses"][tick]["v_rad_s"]:
                raise ValueError("Hold velocity mismatch")
            if tick==len(torques):
                break
            torque=np.asarray(torques[tick])
            for sub in range(4):
                index=len(trace)
                def observe(plant,pos,velocity,applied,density):
                    nonlocal max_projection_error
                    a=replay.access.loaded.payload.acceleration(plant,pos,velocity,applied,density,delta=delta,payload_kg=payload_kg)
                    if len(trace)==index:
                        load=beam.inertia.wrench(plant,pos,velocity,a,payload_kg,[0.,0.,0.])
                        error=abs(load["projected_elbow_output_nm"]-applied[elbow])
                        if not np.isfinite(error) or error>1e-8:
                            raise ValueError("Elbow projection mismatch")
                        max_projection_error=max(max_projection_error,float(error))
                        result=beam.response(plant,stiffness,(pos,velocity,a),payload_kg,load,"effective")
                        trace.append(dict(q_rad=pos.tolist(),v_rad_s=velocity.tolist(),a_rad_s2=a.tolist(),
                                          peak_stress_pa=result["peak_stress_pa"],tip_local_m=result["tip_local_m"],
                                          tip_displacement_m=result["tip_displacement_m"]))
                    return a
                q,v=fb.midpoint_step(arm,q,v,torque,1/192,plant_acceleration=observe)
        if q.tolist()!=arrival["q_rad"] or v.tolist()!=arrival["v_rad_s"]:
            raise ValueError("Final stage state mismatch")
        prior=arrival
        stages[stage]=dict(first_substep=start,end_substep_exclusive=len(trace),commands=len(torques),
                           verified_boundaries=len(qs),torque_sha256=fb.bc._digest(torques))
    peaks={m:max(range(len(trace)),key=lambda i:trace[i][m]) for m in ("peak_stress_pa","tip_displacement_m")}
    return dict(plant_sha256=identity,forearm_mass_kg=link.mass_kg(2700.),trace_sha256=fb.bc._digest(trace),
                stages=stages,samples=trace,peak_substeps=peaks,max_elbow_balance_error_nm=max_projection_error,
                elapsed_s=len(trace)/192,final_state={k:prior[k] for k in ("q_rad","v_rad_s")})


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_revised_structure.v1",cases=cases,
        source_sha256={k:s[1] for k,s in SOURCES.items()},payload_kg=.25,plant_hz=192,controller_hz=48,
        scope="Right-hand acceleration and instantaneous clamped tube response at every substep start. "
              "Includes both holds, distal links and TCP point load. No successor torque at final state; "
              "no continuous peak bound, flexible-body vibration, joint compliance or material qualification."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
