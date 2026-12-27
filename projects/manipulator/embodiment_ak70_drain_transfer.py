"""One existing drain-collar task for the encoder-selected drive from its own release."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_encoder_ak70_commission as drive

enc=drive.enc
AK70=("embodiment-encoder-ak70-v1.json","18e92fffb562c7886b03183a5bdb3c673a3d3740b25db5454fb4dc008fcc598d")
DRAIN=enc.route.DRAIN


def release(doc):
    drive.validate_handoffs(doc)
    p=doc["plan"]
    if (doc["status"]!="passed" or not all(doc["checks"].values()) or p["design"]["drive"]!=drive.DRIVE
            or p["payload_kg"]!=.1 or p["clock_ticks"]!=[64,16,64]
            or p["catalog_sha256"]!=drive.catalog.CATALOG_SHA):
        raise ValueError("Invalid selected drive or release")
    return doc["release"]


def report():
    verified = enc.io.pinned(AK70)
    return execute(verified, release(verified), AK70, expected_gates=set(verified["checks"]))


def execute(verified, state, commission_source, *, expected_gates):
    """Replay the registered task from a caller-verified, design-specific commissioning release."""
    io,cube=enc.io,enc.cube
    fixture=io.pinned(DRAIN)
    p,reg=verified["plan"],fixture["registration"]
    if (io.digest(reg)!=fixture["registration_sha256"] or reg["ticks"]!=64 or reg["limits"]!=p["limits"]
            or reg["caps"]!=p["caps"] or reg["model_sha256"]!=p["policy_sha256"] or reg["rates_hz"]!=p["rates_hz"]):
        raise ValueError("Unmatched source registration")
    docs={n:io.pinned((n,h)) for n,h in reg["sources"].items()}
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    donor,prep=docs[src.NOMINAL[0]],docs[src.parent.PREP[0]]
    model_doc=docs[enc.cam.learned.CUBE[0]]
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    source_arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    arm=geo.section_arm(source_arm,p["section_mm"])
    props=geo.properties(arm)
    if ("properties" in verified and props!=verified["properties"]) or props["design_sha256"]!=p["design"]["arm_sha256"]:
        raise ValueError("Changed design geometry")
    hist,train=cube.pan.banks(source_arm,docs[cube.pan.prior.curriculum.audit.CARTON[0]],
                              docs[enc.cam.learned.SLIDES[0]]["training_rows"])
    mid=cube.midpoint(cube.adapter.fmt.ROOT)
    direct,pan,label=[docs[r[0]] for r in (cube.prior.DIRECT,cube.d.selector.PAN,enc.route.drain.RELEASE)]
    append=cube.pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,[dict(goal_m=direct["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],pan["tool_m"])]+
        [dict(goal_m=mid["registration"]["goals_m"][0],tool_m=direct["tool_m"])])
    hist=append(hist,[dict(goal_m=model_doc["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],label["tool_m"])])
    train+=model_doc["additions"]
    if io.digest(hist)!=reg["history_sha256"] or io.digest(train)!=reg["training_sha256"]:
        raise ValueError("Different original drain exclusion or training bank")
    hist=append(hist,[dict(goal_m=p["goal_m"],tool_m=verified["tool_m"])])
    goal=reg["geometry"]["goal_m"]
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    if tool.tolist()!=verified["tool_m"]:
        raise ValueError("Different Cartesian release")
    plan=dict(sources=dict((commission_source,DRAIN)),registration_sha256=fixture["registration_sha256"],design=p["design"],
              release_sha256=io.digest(state),hold_trace=verified["commissioning"]["hold"]["run"]["trace_sha256"],
              geometry=reg["geometry"],model=p["policy_sha256"],payload_kg=p["payload_kg"],ticks=64,rates_hz=p["rates_hz"],
              caps=p["caps"],limits=p["limits"],history_sha256=io.digest(hist),training_sha256=io.digest(train),
              history_min_m=reg["historical_min_m"],training_min_m=reg["training_min_m"])
    seal=io.digest(plan)
    gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
    gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=plan["history_min_m"]
    out=dict(schema="daedalus.ak70_drain_transfer.v1" if commission_source==AK70 else "daedalus.section_drain_transfer.v1",plan=plan,plan_sha256=seal,start=state,tool_m=tool.tolist(),
             admission=gate,status="excluded",command_m=None,ik=None,start_static=None,target_static=None,run=None,checks=None,
             scope="Previously evaluated drain-collar fixture, distinct from encoder selection. Independent task from the same "
                   "commissioning release, not a continuation from the encoder endpoint or a new held-out family.")
    if not gate["admitted"]:
        return out
    frame=docs[cube.pan.prior.curriculum.audit.MODEL[0]]["evaluation_frame"]
    rot,off=cube.adapter.frame(frame)
    cmd=cube.adapter.predict(model_doc["model"],1000*(rot.T@(tool-off)),1000*(rot.T@(np.array(goal)-off)),frame)["radial"]
    out.update(command_m=cmd,status="abstained")
    if cmd is None:
        return out
    ik=bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
    out.update(ik=ik,status="ik_failed")
    if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
        return out
    q1=ik["retarget_q_rad"]
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    for name,q,point in (("start_static",state["q_rad"],tool),("target_static",q1,goal)):
        out[name]=dowel.endpoint(arm,props,stock,q,point,p["design"]["mass_kg"],dict(donor,payload_kg=drive.MASS))
    out["status"]="withheld_static"
    if not all(out[n]["eligible"] for n in ("start_static","target_static")):
        return out
    run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,q1,goal,64,p["design"]["inertia_kg_m2"],prep,mass=drive.MASS)
    enc.comparison.verify_trace(run,state)
    if run["checks"]["completed"] and (run["trace"][-1]["tick"]!=64 or not np.allclose(run["trace"][-1]["reference_q_rad"],q1,atol=1e-14,rtol=0)):
        raise ValueError("Changed execution endpoint")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=out["target_static"]["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
    if set(checks)!=expected_gates:
        raise ValueError("Task gate roster mismatch")
    out.update(checks=checks,run=run,status="passed" if all(checks.values()) else "failed")
    return out


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
