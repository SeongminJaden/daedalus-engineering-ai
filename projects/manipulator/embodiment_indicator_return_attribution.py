"""Gravity-only controls on archived achieved poses and one conditional 48-tick return."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_indicator_return_one_second as one
from .embodiment_detour_loaded_gravity import static_at

io,cap,sim=one.io,one.cap,one.sim
SOURCE=("embodiment-indicator-return-one-second-v1.json","dd27823f1ca468df6cda7eae905825c6840a66eaee290af9507c4a4de405cf37")
TICKS=48


def diagnose(run,arm,mass,inertia,limit):
    beam=cap.loaded.loaded.replay.SCHEDULE.parent.beam.beam
    section=beam.section(arm)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    shoulder=next(i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder")
    rows=run["trace"]
    if io.digest(rows)!=run["trace_sha256"]:
        raise ValueError("Changed control trace")
    static=[static_at(arm,section,elbow,np.array(r["q_rad"]),mass) for r in rows]
    w=max(run["beam"],key=lambda b:b["stress_pa"])
    i=w["tick"]
    index=i-(w["side"]=="incoming")
    tau=np.array(rows[index]["command"]["applied_nm"])
    q,v=[np.array(rows[i][k]) for k in ("q_rad","qd_rad_s")]
    acc=cap.loaded.payload.plant(shoulder,inertia,mass)(arm,q,v,tau,2700.)
    response=beam.response(arm,section,(q,v,acc),mass,tau,elbow)
    stress=response["peak_stress_pa"]
    if abs(stress-w["stress_pa"])>1e-6 or stress!=run["stress_pa"]:
        raise ValueError("Unreproduced governing stress")
    maximum=max(r["stress_pa"] for r in static)
    return dict(static=static,peak=w,command_tick=index,applied_nm=tau.tolist(),achieved_acc_rad_s2=acc.tolist(),
                static_peak_pa=maximum,same_pose_static_pa=static[i]["stress_pa"],
                dynamic_minus_stationary_pa=stress-static[i]["stress_pa"],
                attempt_retime=bool(maximum<=limit<stress))


def audit():
    old,prep,work,budget=map(io.pinned,(SOURCE,cap.source.parent.PREP,one.prior.duty.WORK,one.prior.BUDGET))
    p=old["protocol"]
    ident=p["identity"]
    if io.digest(p)!=old["protocol_sha256"] or old["assessment"]["failed"]!=["stress_cap"]:
        raise ValueError("Different failed motion")
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.60))
    if geo.properties(arm)["design_sha256"]!=ident["arm_sha256"] or prep["limits"]!=p["limits"]:
        raise ValueError("Changed plant")
    extra=(TICKS-p["ticks"])/p["rates_hz"][0]
    protocol=dict(p,sources=dict([SOURCE,*p["sources"].items()]),ticks=TICKS,revised_batch_s=p["revised_batch_s"]+extra,
                  available_integral_nm2_s=p["available_integral_nm2_s"]+extra*p["rms_cap_nm"]**2,
                  rule="One 1.5 s quintic only if all 1 s achieved poses pass static stress and measured dynamic peak exceeds cap.")
    seal=io.digest(protocol)
    diagnosis=diagnose(old["run"],arm,p["payload_kg"],ident["inertia_kg_m2"],p["caps"]["stress_pa"])
    run=assessment=prefix_rms=None
    if diagnosis["attempt_retime"]:
        target=p["target"]
        goal=forward_kinematics(arm,target["q_rad"]).tool_position().tolist()
        stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run=cap.loaded.movement(arm,arm,stock,p["start"],target["reference_q_rad"],goal,TICKS,
                                ident["inertia_kg_m2"],prep,mass=p["payload_kg"])
        assessment=one.prior.assess(run,p["start"],target,protocol)
        if assessment["shoulder_rms_nm"] is not None:
            plan=next(r for r in budget["rows"] if r["identity"]==ident)["reports"]["4_visits_3.50Nm"]
            prefix=[work["unique_traces"][h]["metrics"] for h in plan["phase_trace_sha256"][:3]]
            exposure=math.fsum(m["duration_s"]*m["axes"][1]["rms_applied_nm"]**2 for m in prefix)
            duration=TICKS/p["rates_hz"][0]
            prefix_rms=math.sqrt((exposure+duration*assessment["shoulder_rms_nm"]**2)/(sum(m["duration_s"] for m in prefix)+duration))
    return dict(schema="daedalus.indicator_return_attribution.v1",protocol=protocol,protocol_sha256=seal,
                diagnosis=diagnosis,run=run,assessment=assessment,actual_prefix_rms_nm=prefix_rms,
                scope="Gravity-only stress at the same achieved configurations. The difference in scalar peak stress "
                "is a counterfactual comparison, not an additive component decomposition. No subsequent task executed.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
