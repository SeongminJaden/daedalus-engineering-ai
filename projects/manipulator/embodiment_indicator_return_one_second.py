"""One 32-tick return using the failed eight-tick experiment's sealed endpoints."""
import math
from core.assembly import forward_kinematics
from . import embodiment_indicator_return_trial as prior

io,cap,sim=prior.io,prior.cap,prior.sim
CONTROL=("embodiment-indicator-return-trial-v1.json","8bb1d87658b91008e1857f5d87bf473f881178f1f6e9f8002625ebd4a2dceae5")
TICKS=32


def audit():
    old,budget,work,prep=map(io.pinned,(CONTROL,prior.BUDGET,prior.duty.WORK,cap.source.parent.PREP))
    p=old["protocol"]
    ident=p["identity"]
    if (old["protocol_sha256"]!=io.digest(p) or p["ticks"]!=8 or not old["assessment"]["failed"]
            or old["run"]["trace_sha256"]!=io.digest(old["run"]["trace"]) or prior.state(old["run"]["trace"][0])!=p["start"]):
        raise ValueError("Different eight-tick control")
    plan=next(r for r in budget["rows"] if r["identity"]==ident)["reports"]["4_visits_3.50Nm"]
    hashes=plan["phase_trace_sha256"][:3]
    if (hashes[-1]!=p["start_trace"] or plan["phase_trace_sha256"][3]!=p["next_trace"] or
            plan["remaining_integral_nm2_s"]!=p["available_integral_nm2_s"]):
        raise ValueError("Different visit roster")
    hz=p["rates_hz"][0]
    extra=(TICKS-p["ticks"])/hz
    protocol=dict(p,sources=dict([CONTROL,prior.duty.WORK,*p["sources"].items()]),ticks=TICKS,old_deadline_s=p["ticks"]/hz,
                  rms_cap_nm=plan["rms_cap_nm"],revised_batch_s=plan["total_s"]+extra,
                  available_integral_nm2_s=plan["remaining_integral_nm2_s"]+extra*plan["rms_cap_nm"]**2,
                  rule="One 32-tick quintic; other two return slots remain 8 ticks each. No successor replay.")
    seal=io.digest(protocol)
    start,target=p["start"],p["target"]
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.60))
    if geo.properties(arm)["design_sha256"]!=ident["arm_sha256"] or p["limits"]!=prep["limits"]:
        raise ValueError("Mismatched plant or gates")
    goal=forward_kinematics(arm,target["q_rad"]).tool_position().tolist()
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=cap.loaded.movement(arm,arm,stock,start,target["reference_q_rad"],goal,TICKS,ident["inertia_kg_m2"],prep,mass=p["payload_kg"])
    assessment=prior.assess(run,start,target,protocol)
    prefix=[work["unique_traces"][h]["metrics"] for h in hashes]
    return_rms=assessment["shoulder_rms_nm"]
    actual_prefix_rms=None
    if return_rms is not None:
        duration=TICKS/hz
        exposure=math.fsum(m["duration_s"]*m["axes"][1]["rms_applied_nm"]**2 for m in prefix)+duration*return_rms**2
        actual_prefix_rms=math.sqrt(exposure/(duration+math.fsum(m["duration_s"] for m in prefix)))
    return dict(schema="daedalus.indicator_return_one_second.v1",protocol=protocol,protocol_sha256=seal,run=run,
                assessment=assessment,actual_prefix_rms_nm=actual_prefix_rms,
                old_deadline_error_m=next((r["error_m"] for r in run["trace"] if r["tick"]==8),None),
                control_terminal_error_m=old["run"]["trace"][-1]["error_m"],control_failed=old["assessment"]["failed"],
                scope="Exploratory retiming on reused synthetic motion. Four-visit budget is conditional; "
                      "observed prefix ends after this return. No refitting or subsequent task execution.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
