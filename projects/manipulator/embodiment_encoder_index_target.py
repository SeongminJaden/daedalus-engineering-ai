"""One authored encoder index-face standoff, registered before Cartesian policy evaluation."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_cam_follower_choice as cam
from . import embodiment_learned_drain_replay as comparison

io,cube,route = cam.io,cam.cube,cam.route
CAM = ("embodiment-frame-cam-follower-choice-v1.json",
       "187b27ffc9bba06662dff3f4d4e486fa28f0284fea1bbd46c35d3c04b04360cb")
FIXTURE = dict(family="encoder index face",axis_center_mm=[520,220,80],index_radius_mm=20,
               radial_direction="+X",face_normal="+Z",axial_standoff_mm=15)
CLOCK = 64


def goal():
    x,y,z = FIXTURE["axis_center_mm"]
    return [(x+FIXTURE["index_radius_mm"])/1000,y/1000,(z+FIXTURE["axial_standoff_mm"])/1000]


def banks(arm,cam_doc,docs):
    carton = docs[cube.pan.prior.curriculum.audit.CARTON[0]]
    slides = docs[cam.learned.SLIDES[0]]
    direct,pan,static,label,drain,reset,rim = [docs[ref[0]] for ref in
        (cube.prior.DIRECT,cube.d.selector.PAN,cam.learned.CUBE,route.drain.RELEASE,cam.CHAIN,route.DRAIN,cam.RIM)]
    hist,train = cube.pan.banks(arm,carton,slides["training_rows"])
    append = cube.pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    midpoint = cube.midpoint(cube.adapter.fmt.ROOT)
    groups = [(direct["registration"]["goal_m"],[direct["tool_m"],pan["tool_m"]]),
              (midpoint["registration"]["goals_m"][0],[direct["tool_m"]]),
              (static["registration"]["goal_m"],[direct["tool_m"],label["tool_m"]]),
              (drain["registration"]["goal_m"],[reset["tool_m"],drain["tool_m"]]),
              (rim["registration"]["geometry"]["goal_m"],[rim["tool_m"]])]
    for xyz,tools in groups:
        hist = append(hist,[dict(goal_m=xyz,tool_m=t) for t in tools])
    train += static["additions"]
    p = cam_doc["registration"]
    if io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_sha256"]:
        raise ValueError("Changed historical or training registry")
    tools = {tuple(r["tool_m"]) for r in cam_doc["rows"]}
    return append(hist,[dict(goal_m=p["fixture"]["goal_m"],tool_m=t) for t in sorted(tools)]),train


def report():
    old = io.pinned(CAM)
    p = old["registration"]
    if io.digest(p)!=old["registration_sha256"]:
        raise ValueError("Invalid parent registration")
    docs = {name:io.pinned((name,sha)) for name,sha in p["sources"].items()}
    dowel = cam.seq.prior.static.dowel
    geo,bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    src = cam.seq.prior.replay.source
    donor,prep,label = [docs[r[0]] for r in (src.NOMINAL,src.parent.PREP,route.drain.RELEASE)]
    _,state = route.drain.loaded.verified_release(docs[route.drain.loaded.HEAVY[0]],donor,prep)
    if state!=label["release"] or io.digest(state)!=p["short_release_sha256"]:
        raise ValueError("Invalid achieved release")
    arms = {name:geo.section_arm(bc._changed_forearm_length(bc.build_arm(),offset),tuple(donor["section_mm"]))
            for name,offset in dowel.LENGTHS}
    hist,train = banks(arms["short"],old,docs)
    plan = dict(p,fixture=dict(FIXTURE,goal_m=goal()),history_sha256=io.digest(hist),sources={**p["sources"],**dict([CAM])},
                ticks=CLOCK,rates_hz=[32,256],objective="One short-arm movement if static eligible; prefer regression then radial. No replacements.")
    seal = io.digest(plan)
    model = docs[cam.REG[0]]["model"]
    base = docs[cam.learned.CUBE[0]]["model"]
    if plan["policies"]!={"regression":model["sha256"],"radial":base["sha256"]}:
        raise ValueError("Changed frozen policies")
    frame = docs[cube.pan.prior.curriculum.audit.MODEL[0]]["evaluation_frame"]
    rot,off = cube.adapter.frame(frame)
    rows = []
    short_stock = None
    for name,arm in arms.items():
        props = geo.properties(arm)
        design, = [r for r in docs[cam.LENGTHS[0]]["cases"] if r["length_case"]==name]
        if props["design_sha256"]!=design["design_sha256"]:
            raise ValueError("Changed plant geometry")
        stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        if name=="short":
            short_stock=stock
        tool = forward_kinematics(arm,state["q_rad"]).tool_position()
        gate = cube.pan.fixture.prior.s.admission(goal(),tool,hist,train)
        gate["admitted"] = gate["admitted"] and gate["historical_goal_gap_m"]>=plan["minimum_history_m"]
        actions = {"regression":None,"radial":None}
        if gate["admitted"]:
            delta = cam.learned.predict(model,np.subtract(goal(),tool))
            actions["regression"] = None if delta is None else (tool+delta).tolist()
            actions["radial"] = cube.adapter.predict(base,1000*(rot.T@(tool-off)),
                1000*(rot.T@(np.asarray(goal())-off)),frame)["radial"]
        for policy,cmd in actions.items():
            row = dict(design=name,design_sha256=design["design_sha256"],mass_kg=design["modeled_mass_kg"],
                       start_kind="achieved" if name=="short" else "prescribed_same_joint_angles",
                       tool_m=tool.tolist(),policy=policy,admission=gate,status="excluded" if not gate["admitted"] else "abstained",
                       command_m=cmd,command_error_m=None,ik=None,endpoint=None,run=None)
            if cmd is not None:
                ik = bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
                row.update(ik=ik,status="ik_failed",command_error_m=math.dist(cmd,goal()))
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    ep = dowel.endpoint(arm,props,stock,ik["retarget_q_rad"],goal(),row["mass_kg"],dict(donor,payload_kg=.150))
                    row.update(endpoint=ep,status="static_pass" if ep["eligible"] else "static_failed")
            rows.append(row)
    selected = next((r for r in rows if r["design"]=="short" and r["status"]=="static_pass"),None)
    if selected:
        arm = arms["short"]
        run = route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,short_stock,state,selected["ik"]["retarget_q_rad"],
              goal(),CLOCK,donor["identity"]["inertia_kg_m2"],prep,mass=.150)
        comparison.verify_trace(run,state)
        checks = {k:v for k,v in run["checks"].items() if k not in ("terminal_speed","terminal_joint")}
        checks.update(mass=selected["endpoint"]["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                      stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
        if set(checks)!=set(label["checks"]):
            raise ValueError("Different task gates")
        selected.update(status="dynamic_pass" if all(checks.values()) else "dynamic_failed",run=run,checks=checks)
    return dict(schema="daedalus.encoder_index_target.v1",plan=plan,plan_sha256=seal,rows=rows,
                scope="Single newly authored synthetic fixture; shared design releases, policies and benchmark history. "
                      "Point motion only. No optical sensing, contact, installed fixture geometry or hardware.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
