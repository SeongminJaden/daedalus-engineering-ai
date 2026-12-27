"""One counterfactual 48-tick second return with revised whole-batch duty accounting."""
import math
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_heavy_second_return as prior

io,sim=cap.io,cap.sim
SOURCE=("embodiment-heavy-second-return-v1.json","74010e0505efbc3771b727a217acdcf27a5fd14e07b7894a7bfd2f1e04924509")
TICKS=48


def audit():
    refs=(SOURCE,prior.FRESH,prior.relay.PARENT,prior.control.prior.RESET,prior.control.BUDGET,prior.control.RELAY,cap.source.parent.PREP)
    old,fresh,heavy,reset,budget,archived,prep=map(io.pinned,refs)
    start,target,plan=prior.lineage(fresh,heavy,reset,budget,archived)
    p=old["protocol"]
    if (io.digest(p)!=old["protocol_sha256"] or old["operational_status"]!="withheld_prefix_rms" or
            p["start"]!=start or p["target"]!=target or p["ticks"]!=8 or not old["assessment"]["failed"] or
            old["run"]["trace_sha256"]!=io.digest(old["run"]["trace"]) or p["identity"]!=heavy["protocol"]["identity"]):
        raise ValueError("Changed prior return")
    before=fresh["duty"]
    if before["within_prefix_budget"] is not False or before["rms_budget_nm"]!=plan["rms_cap_nm"]:
        raise ValueError("Different prefix budget")
    hz=p["rates_hz"][0]
    duration=TICKS/hz
    extra=(TICKS-p["ticks"])/hz
    cap_rms=plan["rms_cap_nm"]
    batch=heavy["protocol"]["revised_batch_s"]+extra
    pre_i=before["prefix_s"]*before["prefix_shoulder_rms_nm"]**2
    protocol=dict(p,sources=dict(refs),ticks=TICKS,old_ticks=p["ticks"],old_batch_s=batch-extra,
                  revised_batch_s=batch,rms_cap_nm=cap_rms,available_integral_nm2_s=batch*cap_rms**2-pre_i)
    seal=io.digest(protocol)
    ident=p["identity"]
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.66))
    if geo.properties(arm)["design_sha256"]!=ident["arm_sha256"] or p["limits"]!=prep["limits"]:
        raise ValueError("Different plant")
    goal=forward_kinematics(arm,target["q_rad"]).tool_position().tolist()
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=cap.loaded.movement(arm,arm,stock,start,target["reference_q_rad"],goal,TICKS,ident["inertia_kg_m2"],prep,mass=p["payload_kg"])
    a=prior.control.assess(run,start,target,protocol)
    a["exact_indicator_reuse_if_authorized"]=a.pop("archived_relay_reusable")
    duty=None
    if a["shoulder_rms_nm"] is not None:
        spent=pre_i+duration*a["shoulder_rms_nm"]**2
        prefix_s=before["prefix_s"]+duration
        rem_s=batch-prefix_s
        rem_i=batch*cap_rms**2-spent
        duty=dict(prefix_s=prefix_s,prefix_rms_nm=math.sqrt(spent/prefix_s),remaining_s=rem_s,
                  remaining_integral_nm2_s=rem_i,remaining_rms_ceiling_nm=min(p["peak_cap_nm"],math.sqrt(rem_i/rem_s)) if rem_i>=0 else None)
    return dict(schema="daedalus.heavy_second_return_retime.v1",protocol=protocol,protocol_sha256=seal,run=run,
                assessment=a,old_deadline_error_m=next((r["error_m"] for r in run["trace"] if r["tick"]==p["ticks"]),None),
                original_return_error_m=old["run"]["trace"][-1]["error_m"],conditional_duty=duty,
                operational_status="withheld_prefix_rms",successor=None,
                scope="Fixed simulation-only intervention. The measured prefix breaching its budget precedes both returns; "
                      "a changed schedule cannot retroactively authorize it. No remaining visit or return is credited.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
