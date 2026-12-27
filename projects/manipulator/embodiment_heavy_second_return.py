"""Conditional registered eight-tick second return after the over-budget measured prefix."""
import math
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_heavy_relay_successor as relay

io,sim=cap.io,cap.sim
control=relay.heavy.control
FRESH=("embodiment-heavy-relay-successor-v1.json","2db459279a3fb808578e6a75b8e406a2cdd498082c6fa779f712c7323572b913")


def lineage(fresh,heavy,reset,budget,archived):
    r=fresh["result"]
    identity=heavy["protocol"]["identity"]
    plan=next(row for row in budget["rows"] if row["identity"]==identity)["reports"]["4_visits_3.50Nm"]
    d=next(row for row in reset["rows"] if row["identity"]==identity)
    registered=next(row for row in archived["rows"] if row["start"]["identity"]==identity)
    source=r["run"]
    first=d["result"]["run"]
    if (fresh["registration"]["sha256"]!=io.digest(fresh["registration"]["body"]) or
            fresh["registration"]["body"]["parent_trace_sha256"]!=heavy["run"]["trace_sha256"] or
            r["assessment"]["passed"] is not True or io.digest(source["trace"])!=source["trace_sha256"] or
            control.state(source["trace"][0])!=heavy["assessment"]["final"] or
            plan["visits"]!=["indicator","relay","indicator","relay"] or plan["missing_returns"][1]["after_visit"]!=2):
        raise ValueError("Changed predecessor or second-return registration")
    gap=plan["missing_returns"][1]
    start,target=control.state(source["trace"][-1]),control.state(first["trace"][0])
    if (plan["phase_trace_sha256"][3:5]!=[registered["run"]["trace_sha256"],first["trace_sha256"]] or
            gap["from_state"]!=io.digest(control.state(registered["run"]["trace"][-1])) or
            gap["to_state"]!=io.digest(target) or target!=d["release"] or
            plan["allocated_return_s"]/len(plan["missing_returns"])!=.25):
        raise ValueError("Wrong reference source or registered duration")
    return start,target,plan


def audit():
    refs=(FRESH,relay.PARENT,control.prior.RESET,control.BUDGET,control.RELAY,cap.source.parent.PREP)
    fresh,heavy,reset,budget,archived,prep=map(io.pinned,refs)
    start,target,plan=lineage(fresh,heavy,reset,budget,archived)
    p=heavy["protocol"]
    ident=p["identity"]
    before=fresh["duty"]
    if p["limits"]!=prep["limits"] or before["rms_budget_nm"]!=plan["rms_cap_nm"] or before["within_prefix_budget"] is not False:
        raise ValueError("Different prefix gate or plant limits")
    duration=.25
    prefix_s=before["prefix_s"]
    pre_integral=prefix_s*before["prefix_shoulder_rms_nm"]**2
    remaining=p["revised_batch_s"]*plan["rms_cap_nm"]**2-pre_integral
    protocol=dict(sources=dict(refs),start=start,target=target,start_trace=fresh["result"]["run"]["trace_sha256"],
                  registered_start_sha256=plan["missing_returns"][1]["from_state"],target_sha256=io.digest(target),
                  ticks=8,rates_hz=p["rates_hz"],identity=ident,payload_kg=p["payload_kg"],limits=p["limits"],
                  caps=p["caps"],peak_cap_nm=plan["peak_cap_nm"],available_integral_nm2_s=remaining,
                  role="offline counterfactual only; operational continuation withheld by measured prefix RMS")
    seal=io.digest(protocol)
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.66))
    if geo.properties(arm)["design_sha256"]!=ident["arm_sha256"]:
        raise ValueError("Different return plant")
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    goal=forward_kinematics(arm,target["q_rad"]).tool_position().tolist()
    run=cap.loaded.movement(arm,arm,stock,start,target["reference_q_rad"],goal,8,ident["inertia_kg_m2"],prep,mass=p["payload_kg"])
    a=control.assess(run,start,target,protocol)
    a["archived_indicator_reusable"]=a.pop("archived_relay_reusable")
    conditional=None
    if a["shoulder_rms_nm"] is not None:
        exposure=pre_integral+duration*a["shoulder_rms_nm"]**2
        remainder_s=p["revised_batch_s"]-prefix_s-duration
        allowance=p["revised_batch_s"]*plan["rms_cap_nm"]**2-exposure
        conditional=dict(prefix_s=prefix_s+duration,prefix_rms_nm=math.sqrt(exposure/(prefix_s+duration)),
                         remaining_s=remainder_s,remaining_integral_nm2_s=allowance,
                         remaining_rms_ceiling_nm=min(plan["peak_cap_nm"],math.sqrt(allowance/remainder_s)) if allowance>=0 else None)
    return dict(schema="daedalus.heavy_second_return.v1",protocol=protocol,protocol_sha256=seal,
                operational_status="withheld_prefix_rms",run=run,assessment=a,conditional_duty=conditional,
                successor=None,scope="No later visit executed or credited. The residual whole-batch allowance is arithmetic only.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
