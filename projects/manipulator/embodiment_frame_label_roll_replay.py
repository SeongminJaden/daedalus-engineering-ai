"""One closed-loop label-roll movement for two identical admitted cube actions."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_selected_sequence as seq
from . import embodiment_frame_demo_adapter as adapter
from . import embodiment_frame_carton_pan_choice as panel

SOURCE=("embodiment-frame-diagonal-cube-transfer-v1.json","f21757d6b6952107d63ed747631c746aad98e000e154c3280e677ae9bb11c109")
TICKS=32
io=seq.io


def target_for_shared_action(doc):
    if not doc["admission"]["admitted"]:
        return None
    methods=doc["rows"]["cube"]
    if set(methods)!={"hull","radial"} or methods["hull"]!=methods["radial"]:
        raise ValueError("Cube actions differ")
    action=methods["radial"]
    if action["status"]!="static_pass":
        return None
    key=action["endpoint_id"]
    witness=doc["endpoints"][key]
    ep=witness["static"]
    if (key!=io.digest(action["command_m"]) or ep is None or not ep["eligible"] or
            set(ep["checks"])!={"position","travel","mass","holding","stress","displacement","nonadjacent_stock"}
            or not all(ep["checks"].values()) or ep["q_rad"]!=witness["ik"]["retarget_q_rad"]):
        raise ValueError("Invalid static witness")
    return action["command_m"],ep["q_rad"]


def report():
    src=seq.prior.replay.source
    refs=(SOURCE,seq.prior.static.FIXTURE,src.NOMINAL,src.parent.PREP,seq.prior.static.MODEL)
    doc,fixture,donor,prep,framed=map(io.pinned,refs)
    reg=doc["registration"]
    if (io.digest(reg)!=doc["registration_sha256"] or doc["model"]["sha256"]!=reg["model_sha256"]
            or io.digest(doc["model"]["body"])!=reg["model_sha256"] or reg["design"]!=donor["identity"]
            or reg["caps"]!=donor["caps"] or prep["limits"]!=donor["limits"] or
            reg["payload_kg"]!=seq.selection.timing.loaded.MASS or
            any(reg["sources"].get(name)!=sha for name,sha in (refs[1],refs[2],refs[4]))):
        raise ValueError("Unmatched policy or commissioning")
    state=seq.prior.replay.check_release(fixture,donor)
    if io.digest(state)!=reg["start_sha256"]:
        raise ValueError("Changed achieved release")
    selected=target_for_shared_action(doc)
    plan=dict(sources=dict(refs),static_registration_sha256=doc["registration_sha256"],
              model=reg["model_sha256"],start_sha256=reg["start_sha256"],
              commissioning_trace_sha256=donor["commissioning"]["hold"]["trace_sha256"],
              design=reg["design"],goal_m=reg["goal_m"],payload_kg=reg["payload_kg"],ticks=TICKS,rates_hz=[32,256],
              caps=reg["caps"],limits=prep["limits"],fixed_action_and_joint_target=selected)
    result=dict(schema="daedalus.frame_label_roll_replay.v1",plan=plan,plan_sha256=io.digest(plan),
                baseline=doc["rows"]["signed_axis"],run=None,checks=None,decisions={k:dict(status=v["status"],trace=None)
                for k,v in doc["rows"]["cube"].items()},qualified_end=None,
                scope="One exploratory synthetic replay of the reused fixture, starting at a verified commissioning release. "
                      "Both cube methods share an action. No contact or hardware measurement.")
    if selected is None:
        return result
    command,target=selected
    dowel=seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if geo.properties(arm)!=donor["properties"]:
        raise ValueError("Changed plant")
    frame=framed["evaluation_frame"]
    rot,offset=adapter.frame(frame)
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    predicted=adapter.predict(doc["model"],1000*(rot.T@(tool-offset)),1000*(rot.T@(np.asarray(reg["goal_m"])-offset)),frame)
    if any(v!=command for v in predicted.values()):
        raise ValueError("Changed policy query")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=seq.selection.timing.movement(arm,stock,state,target,reg["goal_m"],TICKS,reg["design"]["inertia_kg_m2"],prep)
    trace=run["trace"]
    if (io.digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in state.items())
            or (run["checks"]["completed"] and (trace[-1]["tick"]!=TICKS or not np.allclose(trace[-1]["reference_q_rad"],target,atol=1e-14,rtol=0)))):
        raise ValueError("Invalid closed-loop trace")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=reg["design"]["mass_kg"]<=reg["caps"]["mass_kg"],torque_budget=run["peak_requested_nm"]<=reg["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=reg["caps"]["stress_pa"])
    if set(checks)!=panel.GATES:
        raise ValueError("Different physical gates")
    passed=all(checks.values())
    result.update(checks=checks,run=run,decisions={k:dict(status="passed" if passed else "failed",trace=run["trace_sha256"])
                  for k in predicted},qualified_end={k:trace[-1][k] for k in state} if passed else None)
    return result


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
