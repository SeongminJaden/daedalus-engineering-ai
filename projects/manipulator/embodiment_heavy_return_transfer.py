"""One matched-clock 150 g return on the 3.66 mm arm's own visited states."""
import math
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_relay_release_authorization as gate

control=gate.study.one.prior
io,sim=cap.io,cap.sim
TICKS=48


def audit():
    refs=(gate.PARENT,control.prior.RESET,control.RELAY,control.BUDGET,control.duty.WORK,cap.source.parent.PREP)
    light,reset,relay,budget,work,prep=map(io.pinned,refs)
    p=light["protocol"]
    d,=[r for r in reset["rows"] if r["wall_mm"]==3.66]
    identity=d["identity"]
    next_leg,=[r for r in relay["rows"] if r["start"]["identity"]==identity]
    previous=d["result"]
    before,after=previous["run"],next_leg["run"]
    if (io.digest(p)!=light["protocol_sha256"] or p["ticks"]!=TICKS or light["assessment"]["failed"]!=["stress_cap"]
            or previous["assessment"]["passed"] is not True or next_leg["assessment"]["passed"] is not True
            or p["payload_kg"]!=reset["protocol"]["load_kg"] or p["rates_hz"]!=reset["protocol"]["rates_hz"]
            or p["caps"]!=reset["protocol"]["caps"] or p["limits"]!=prep["limits"] or p["limits"]!=reset["protocol"]["limits"]):
        raise ValueError("Unmatched task protocol")
    for leg in (previous,next_leg):
        if leg["assessment"]["trace_sha256"]!=io.digest(leg["run"]["trace"]) or leg["assessment"]["trace_sha256"]!=leg["run"]["trace_sha256"]:
            raise ValueError("Unmatched source execution")
    start,target=control.state(before["trace"][-1]),control.state(after["trace"][0])
    plan=next(r for r in budget["rows"] if r["identity"]==identity)["reports"]["4_visits_3.50Nm"]
    missing=plan["missing_returns"][0]
    if (io.digest(start)!=missing["from_state"] or io.digest(target)!=missing["to_state"] or target!=d["release"]
            or plan["phase_trace_sha256"][2:4]!=[before["trace_sha256"],after["trace_sha256"]]
            or plan["peak_cap_nm"]!=p["peak_cap_nm"] or plan["rms_cap_nm"]!=p["rms_cap_nm"]):
        raise ValueError("Different missing transition or duty budget")
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.66))
    if geo.properties(arm)["design_sha256"]!=identity["arm_sha256"]:
        raise ValueError("Different plant")
    duration=TICKS/p["rates_hz"][0]
    extra=duration-plan["allocated_return_s"]/len(plan["missing_returns"])
    protocol=dict(sources=dict(refs),identity=identity,start=start,target=target,start_trace=before["trace_sha256"],
                  next_trace=after["trace_sha256"],payload_kg=p["payload_kg"],ticks=TICKS,rates_hz=p["rates_hz"],
                  caps=p["caps"],limits=p["limits"],peak_cap_nm=plan["peak_cap_nm"],rms_cap_nm=plan["rms_cap_nm"],
                  available_integral_nm2_s=plan["remaining_integral_nm2_s"]+extra*plan["rms_cap_nm"]**2,
                  revised_batch_s=plan["total_s"]+extra,rule="Own achieved state, quintic to own release reference.")
    if protocol["revised_batch_s"]!=p["revised_batch_s"]:
        raise ValueError("Different batch clock")
    seal=io.digest(protocol)
    goal=forward_kinematics(arm,target["q_rad"]).tool_position().tolist()
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=cap.loaded.movement(arm,arm,stock,start,target["reference_q_rad"],goal,TICKS,identity["inertia_kg_m2"],prep,mass=p["payload_kg"])
    assessment=control.assess(run,start,target,protocol)
    authorization=gate.authorize(assessment["checks"],run["stop"] is None and run["trace"][-1]["tick"]==TICKS,
                                 assessment["final"],target)
    prefix_rms=None
    if assessment["shoulder_rms_nm"] is not None:
        prefix=[work["unique_traces"][h]["metrics"] for h in plan["phase_trace_sha256"][:3]]
        spent=math.fsum(m["duration_s"]*m["axes"][1]["rms_applied_nm"]**2 for m in prefix)
        prefix_rms=math.sqrt((spent+duration*assessment["shoulder_rms_nm"]**2)/(duration+sum(m["duration_s"] for m in prefix)))
    return dict(schema="daedalus.heavy_return_transfer.v1",protocol=protocol,protocol_sha256=seal,run=run,
                assessment=assessment,authorization=authorization,actual_prefix_rms_nm=prefix_rms,
                stress_change_vs_light_pa=run["stress_pa"]-light["run"]["stress_pa"],
                scope="Both designs use own commissioning and indicator endpoints. One authored return; no successor replay. "
                      "Remaining return motions and four-visit duty remain unmeasured.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
