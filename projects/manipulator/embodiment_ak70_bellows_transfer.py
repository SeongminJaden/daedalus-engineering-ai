"""One prospective bellows crown datum for the unchanged encoder-only drive choices."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_ak70_drain_transfer as previous
from . import embodiment_sealed_drive_dataset as dataset

enc,drive=previous.enc,previous.drive
DATASET=("embodiment-sealed-drive-dataset-v1.json","0afe943550f344ab71eac466cadf0bddd9cd34e1f8f94b5232cc3c540cc5be27")
DRAIN=("embodiment-ak70-drain-transfer-v1.json","f20353e2ccdef7f36cf810168046c6a315c9a2f8c758c1bbbbef5daf2932ffbb")


def fixture():
    center=[420,80,25]
    height,offset=45,15
    return dict(family="bellows crown standoff",frame="robot base",base_center_mm=center,
                free_height_mm=height,axial_standoff_mm=offset,normal="+Z",
                goal_m=[center[0]/1000,center[1]/1000,(center[2]+height+offset)/1000])


def admission_witnesses(goal, tool, history, training, plan, gate):
    """Locate witnesses in the exact hashed registries used by the geometry gate."""
    if enc.io.digest(history) != plan["history_sha256"] or enc.io.digest(training) != plan["training_sha256"]:
        raise ValueError("Geometry registry digest mismatch")
    delta = np.subtract(goal, tool)
    witnesses, reasons = {}, []
    for key, query, points, minimum in (
        ("historical_goal", goal, history[0], plan["historical_min_m"]),
        ("training_goal", goal, [r["goal_m"] for r in training], plan["training_min_m"]),
        ("training_delta", delta, [r["delta_m"] for r in training], plan["training_min_m"]),
    ):
        if not points:
            raise ValueError("Missing geometry registry")
        distance, index = min((math.dist(query, p), i) for i, p in enumerate(points))
        if not math.isfinite(distance) or distance != gate[key + "_gap_m"]:
            raise ValueError("Geometry witness disagrees with gate")
        witnesses[key] = dict(index=index, xyz_m=list(points[index]), distance_m=distance,
                              minimum_m=minimum, margin_m=distance-minimum)
        if distance < minimum:
            reasons.append(key + "_spacing")

    exact = {}
    for key, query, points in (("historical_goal", goal, history[0]), ("historical_delta", delta, history[1])):
        matches = [i for i, point in enumerate(points) if np.allclose(query, point, rtol=0, atol=1e-12)]
        if matches:
            exact[key] = dict(index=matches[0], xyz_m=list(points[matches[0]]))
            reasons.append(key + "_overlap")
    if gate["history_separate"] != (not exact) or gate["admitted"] != (not reasons):
        raise ValueError("Geometry rejection reasons disagree with gate")
    return dict(witnesses=witnesses, exact_matches=exact, rejection_reasons=reasons,
                history_sha256=plan["history_sha256"], training_sha256=plan["training_sha256"],
                lineage="Indices refer to the pinned aggregate registries; original fixture names are unavailable.")


def execute(receipts, *, geometry=None, prior_fixtures=(), explain_admission=False):
    io,cube=enc.io,enc.cube
    verified,cam_doc,encoder,drain=map(io.pinned,(previous.AK70,enc.CAM,drive.controls.prior.attr.SOURCE,DRAIN))
    state=previous.release(verified)
    p,reg=verified["plan"],encoder["plan"]
    if ([r["body"]["choice"] for r in receipts]!=["ak70",None] or io.digest(reg)!=encoder["plan_sha256"]
            or p["goal_m"]!=reg["fixture"]["goal_m"] or drain["start"]!=state
            or p["policy_sha256"]!=reg["policies"]["radial"]):
        raise ValueError("Different selection, release or model")
    docs={n:io.pinned((n,h)) for n,h in reg["sources"].items()}
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    donor,prep=docs[src.NOMINAL[0]],docs[src.parent.PREP[0]]
    model_doc=docs[enc.cam.learned.CUBE[0]]
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    original=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    arm=geo.section_arm(original,p["section_mm"])
    props=geo.properties(arm)
    if props!=verified["properties"] or p["limits"]!=prep["limits"]:
        raise ValueError("Different plant or limits")
    hist,train=enc.banks(original,cam_doc,docs)
    if io.digest(hist)!=reg["history_sha256"] or io.digest(train)!=reg["training_sha256"]:
        raise ValueError("Changed encoder registry")
    add=cube.pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    extra=[dict(goal_m=p["goal_m"],tool_m=r["tool_m"]) for r in encoder["rows"] if r["policy"]=="radial"]
    extra.extend([dict(goal_m=p["goal_m"],tool_m=verified["tool_m"]),
                  dict(goal_m=drain["plan"]["geometry"]["goal_m"],tool_m=drain["tool_m"])])
    for reference in prior_fixtures:
        episode=io.pinned(reference)["experiment"]
        if io.digest(episode["plan"])!=episode["plan_sha256"]:
            raise ValueError("Changed prior fixture plan")
        extra.append(dict(goal_m=episode["plan"]["geometry"]["goal_m"],tool_m=episode["tool_m"]))
    hist=add(hist,extra)
    if geometry is None:
        geometry=fixture()
    goal=geometry["goal_m"]
    tool=forward_kinematics(arm,state["q_rad"]).tool_position()
    if tool.tolist()!=verified["tool_m"]:
        raise ValueError("Different tool position")
    plan=dict(geometry=geometry,selection_sha256=[r["sha256"] for r in receipts],
              sources=dict((DATASET,previous.AK70,enc.CAM,drive.controls.prior.attr.SOURCE,DRAIN,*prior_fixtures)),design=p["design"],
              model=p["policy_sha256"],hold_trace=verified["commissioning"]["hold"]["run"]["trace_sha256"],
              release_sha256=io.digest(state),history_sha256=io.digest(hist),training_sha256=io.digest(train),
              historical_min_m=.020,training_min_m=.004,payload_kg=.100,ticks=64,rates_hz=p["rates_hz"],
              caps=p["caps"],limits=p["limits"],max_runs=1)
    seal=io.digest(plan)
    gate=cube.pan.fixture.prior.s.admission(goal,tool,hist,train)
    gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=plan["historical_min_m"]
    out=dict(plan=plan,plan_sha256=seal,start=state,admission=gate,tool_m=tool.tolist(),
             status="excluded",command_m=None,ik=None,start_static=None,target_static=None,run=None,checks=None)
    if explain_admission:
        out["admission_evidence"]=admission_witnesses(goal,tool,hist,train,plan,gate)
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
    if set(checks)!=set(verified["checks"]):
        raise ValueError("Task gate roster mismatch")
    out.update(checks=checks,run=run,status="passed" if all(checks.values()) else "failed")
    return out


def report():
    dev=dataset.development_bundle(dataset.fmt.ROOT)
    receipts=dataset.reconstruct(dev)
    if receipts!=enc.io.pinned(DATASET)["decisions"]:
        raise ValueError("Different historical decision")
    experiment=execute(receipts)
    scores=[dict(decision_sha256=r["sha256"],choice=r["body"]["choice"],
                 status=experiment["status"] if r["body"]["choice"] else "abstained_on_encoder",
                 trace_sha256=experiment["run"]["trace_sha256"] if r["body"]["choice"] and experiment["run"] else None)
            for r in receipts]
    return dict(schema="daedalus.ak70_bellows_transfer.v1",scores=scores,experiment=experiment,
                scope="Single new geometry-authored synthetic fixture. Fixed before inference; shared commissioning and "
                      "benchmark lineage. Point motion only, no bellows deformation or physical inspection.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
