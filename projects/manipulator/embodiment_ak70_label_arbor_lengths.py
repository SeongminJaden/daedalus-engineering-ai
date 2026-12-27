"""Transfer the fixed short-link design to the archived label-arbor task."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_ak70_short_link_commission as short

loaded, io = short.loaded, short.io
SHORT = ("embodiment-ak70-short-link-commission-v1.json",
         "43fdd4d4a39442b969ca5cb4f0457dcaf112935fce99e6385ebe2b20c56e4388")


def release(doc):
    p = doc["plan"]
    if io.digest(p)!=doc["plan_sha256"] or p["payload_kg"]!=.110 or p["ticks"]!=[64,16,64]:
        raise ValueError("Changed commissioning protocol")
    parent = loaded.enc.cam.seq.prior.replay.source.parent
    state=p["reset"]
    for phase in ("movement","hold"):
        r=doc["commissioning"][phase]
        loaded.enc.comparison.verify_trace(r["run"],state)
        gates=parent.commissioning.MOTION_GATES
        if phase=="hold":
            gates=(*gates,"terminal_joint","terminal_speed","tracking")
        state=parent.phase_handoff(r["run"],gates,p["caps"],p["design"]["mass_kg"])
        if state is None or r["failures"]:
            raise ValueError("Unqualified commissioning")
    if state!=doc["release"]:
        raise ValueError("Wrong release")
    return state


def banks(original, fixture, docs):
    cube=loaded.cube
    reg=fixture["registration"]
    carton, slides, direct, pan = [docs[r[0]] for r in (cube.pan.prior.curriculum.audit.CARTON,
                                    cube.pan.prior.ADAPTED,cube.prior.DIRECT,cube.d.selector.PAN)]
    hist,train=cube.pan.banks(original,carton,slides["training_rows"])
    append=cube.pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    mid=docs[cube.MID[0]]
    hist=append(hist,[dict(goal_m=direct["registration"]["goal_m"],tool_m=t) for t in (direct["tool_m"],pan["tool_m"])]
                     +[dict(goal_m=mid["registration"]["goals_m"][0],tool_m=direct["tool_m"])])
    train+=fixture["additions"]
    if io.digest(hist)!=reg["history_sha256"] or io.digest(train)!=reg["training_sha256"]:
        raise ValueError("Different original label-arbor registry")
    return hist,train,append


def report():
    cube,enc=loaded.cube,loaded.enc
    fixture_ref=enc.cam.learned.CUBE
    fixture, parent, candidate, nominal = map(io.pinned,(fixture_ref,short.control.SOURCE,SHORT,loaded.source.AK70))
    reg=fixture["registration"]
    if (io.digest(reg)!=fixture["registration_sha256"] or fixture["model"]["sha256"]!=reg["model_sha256"]
            or io.digest(fixture["model"]["body"])!=reg["model_sha256"] or reg["goal_m"]!=cube.GOAL
            or candidate["plan"]["parent"]!=parent["plan"]["design"]
            or any(parent["plan"][k]!=candidate["plan"][k] for k in ("caps","limits","payload_kg","policy_sha256","rates_hz","goals_m"))
            or reg["model_sha256"]!=candidate["plan"]["policy_sha256"] or reg["caps"]!=candidate["plan"]["caps"]):
        raise ValueError("Unmatched design or test task")
    if reg["goal_m"] in parent["plan"]["goals_m"].values():
        raise ValueError("Test goal reused from selection")
    docs={n:io.pinned((n,h)) for n,h in reg["sources"].items()}
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    donor,prep=docs[src.NOMINAL[0]],io.pinned(src.parent.PREP)
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    original=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),donor["section_mm"])
    base=geo.section_arm(original,nominal["plan"]["section_mm"])
    changed,_,_=short.intervention.design_pair(geo,bc,nominal)
    hist,train,append=banks(original,fixture,docs)
    variants=[("original",base,parent),("shorter",changed,candidate)]
    starts={label:release(doc) for label,arm,doc in variants}
    origins={label:forward_kinematics(arm,starts[label]["q_rad"]).tool_position() for label,arm,doc in variants}
    hist=append(hist,[dict(goal_m=g,tool_m=origins[k].tolist()) for k in starts for g in parent["plan"]["goals_m"].values()])
    plan=dict(sources=dict((fixture_ref,short.control.SOURCE,SHORT,loaded.source.AK70,src.parent.PREP)),
              goal_m=reg["goal_m"],registration_sha256=fixture["registration_sha256"],fixed_design="shorter",
              policy_sha256=reg["model_sha256"],training_sha256=io.digest(train),history_sha256=io.digest(hist),
              releases={k:io.digest(v) for k,v in starts.items()},caps=reg["caps"],payload_kg=.110,
              seed_rule="Carried joint posture for both designs and the fixed transfer target.",
              ticks=64,rates_hz=[32,256],limits=prep["limits"],max_trials=2)
    seal=io.digest(plan)
    result={}
    rot,off=cube.adapter.frame(docs[cube.pan.prior.curriculum.audit.MODEL[0]]["evaluation_frame"])
    frame=docs[cube.pan.prior.curriculum.audit.MODEL[0]]["evaluation_frame"]
    goal=reg["goal_m"]
    for label,arm,doc in variants:
        state,tool=starts[label],origins[label]
        design=doc["plan"]["design"]
        props=geo.properties(arm)
        if props["design_sha256"]!=design["arm_sha256"] or not prep["limits"]==doc["plan"]["limits"]:
            raise ValueError("Changed physical plant")
        gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
        gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=reg["historical_min_m"]
        r=dict(status="excluded",admission=gate,start=state,tool_m=tool.tolist(),design=design,command_m=None,
               ik=None,start_static=None,target_static=None,run=None,checks=None)
        result[label]=r
        if not gate["admitted"]:
            continue
        cmd=cube.adapter.predict(fixture["model"],1000*(rot.T@(tool-off)),1000*(rot.T@(np.array(goal)-off)),frame)["radial"]
        r.update(command_m=cmd,status="abstained")
        if cmd is None:
            continue
        ik=bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
        r.update(ik=ik,status="ik_failed")
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            continue
        stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        target=ik["retarget_q_rad"]
        for key,q,xyz in (("start_static",state["q_rad"],tool),("target_static",target,goal)):
            r[key]=dowel.endpoint(arm,props,stock,q,xyz,design["mass_kg"],dict(donor,payload_kg=plan["payload_kg"]))
        r["status"]="withheld_static"
        if not all(r[n]["eligible"] for n in ("start_static","target_static")):
            continue
        run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,64,design["inertia_kg_m2"],prep,mass=plan["payload_kg"])
        enc.comparison.verify_trace(run,state)
        checks={k:v for k,v in run["checks"].items() if k not in ("terminal_speed","terminal_joint")}
        checks.update(mass=r["target_static"]["checks"]["mass"],stress_budget=run["stress_pa"]<=plan["caps"]["stress_pa"],
                      torque_budget=run["peak_requested_nm"]<=plan["caps"]["requested_torque_nm"])
        if set(checks)!=loaded.choice.panel.GATES:
            raise ValueError("Different task checks")
        r.update(status="passed" if all(checks.values()) else "failed",run=run,checks=checks)
    return dict(schema="daedalus.ak70_label_arbor_lengths.v1",plan=plan,plan_sha256=seal,cases=result,
                scope="Third fixture excluded from link selection, historically studied with this checkpoint. "
                      "Task reuse by design; original registration bank plus encoder/drain selection requests. "
                      "Shared synthetic simulator and per-design commissioning. No fresh-family or hardware validation.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
