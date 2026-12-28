"""Paired four-knot arc-reference replay on the verified station-two indexing case."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_annular_station_index as prior

arms,fmt=prior.arms,prior.fmt
SOURCE=("embodiment-annular-station-index-v1.json","8231c2199a9d3297ea724a1e71b11936ee1f5ede01d509739318ddb08cec0029")
SEGMENTS=4
TICKS=16


def circle_point(center,radius,theta):
    return np.asarray(center)+radius*np.array([math.cos(theta),math.sin(theta),0.])


def arc_distance(point,center,radius,start,sweep):
    """Euclidean distance to the finite planar arc, including its endpoint caps."""
    relative=np.subtract(point,center)
    angle=math.atan2(relative[1],relative[0])
    directed=(math.copysign(1.,sweep)*(angle-start))%(2*math.pi)
    if directed<=abs(sweep):
        return math.hypot(math.hypot(*relative[:2])-radius,relative[2])
    return min(math.dist(point,circle_point(center,radius,a)) for a in (start,start+sweep))


def measured(arm,runs,center,radius,start,sweep):
    samples=[]
    for run in runs:
        for index,row in enumerate(run["trace"]):
            if samples and index==0:
                continue
            xyz=forward_kinematics(arm,row["q_rad"]).tool_position().tolist()
            samples.append(dict(tick=len(samples),xyz_m=xyz,arc_distance_m=arc_distance(xyz,center,radius,start,sweep)))
    if not samples:
        return None
    errors=[s["arc_distance_m"] for s in samples]
    return dict(samples=samples,max_arc_distance_m=max(errors),rms_arc_distance_m=math.sqrt(sum(e*e for e in errors)/len(errors)))


def advance(run,state,target,cap,mass):
    arms.loaded.enc.comparison.verify_trace(run,state)
    if run["checks"]["completed"] and (run["trace"][-1]["tick"]!=TICKS or math.dist(run["trace"][-1]["reference_q_rad"],target)>1.e-12):
        raise ValueError("Changed segment deadline or endpoint")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=mass<=cap["mass_kg"],torque_budget=run["peak_requested_nm"]<=cap["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=cap["stress_pa"])
    if set(checks)!=arms.loaded.choice.panel.GATES:
        raise ValueError("Changed segment gates")
    return checks,({k:run["trace"][-1][k] for k in state} if all(checks.values()) else None)


def report(root=fmt.ROOT):
    old=fmt.read(root,*SOURCE)
    static=fmt.read(root,*prior.SOURCE)
    index=fmt.read(root,*prior.screen.SOURCE)
    p=old["plan"]
    if (fmt.digest(p)!=old["plan_sha256"] or p["parent_plan_sha256"]!=static["plan_sha256"]
            or p["policy_sha256"]!=index["models"]["conditioned"]["sha256"] or p["ticks"]!=[64,16,64]):
        raise ValueError("Changed station protocol")
    selected=prior.first_common(static["cases"])
    a=selected[0]
    center=index["evaluation"]["center_m"]
    start=math.radians(index["evaluation"]["phase_deg"]+360*a["station"]/index["evaluation"]["stations"])
    sweep=math.radians(a["direction"]*index["rule"]["index_angle_deg"])
    radius=a["radius_m"]
    points=[circle_point(center,radius,start+sweep*i/SEGMENTS).tolist() for i in range(1,SEGMENTS+1)]
    if math.dist(points[-1],p["goal_m"])>1e-12 or p["station"]!=a["station"] or p["direction"]!=a["direction"]:
        raise ValueError("Arc does not reach sealed waypoint")
    points[-1]=p["goal_m"]
    plan=dict(sources=dict((SOURCE,prior.SOURCE,prior.screen.SOURCE)),parent_plan_sha256=old["plan_sha256"],
              center_m=center,radius_m=radius,start_rad=start,sweep_rad=sweep,knots_m=points,ticks_per_knot=TICKS,
              caps=p["caps"],limits=p["limits"],payload_kg=p["payload_kg"],rates_hz=p["rates_hz"],
              gate_rule="Stop on first IK, endpoint static or movement failure. No substitutions.")
    seal=fmt.digest(plan)
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep,donor=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP,src.NOMINAL))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    base=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    short,_,_=arms.short.intervention.design_pair(geo,bc,nominal)
    cases={}
    for name,arm in zip(prior.NAMES,(base,short),strict=True):
        c=old["cases"][name]
        design=static["cases"][name]["design"]
        props=geo.properties(arm)
        if c["status"]!="passed" or not all(c["hold"]["checks"].values()) or props["design_sha256"]!=design["arm_sha256"]:
            raise ValueError("Unverified donor or geometry")
        state=c["start"]
        for phase in ("approach","hold"):
            r=c[phase]["run"]
            enc.comparison.verify_trace(r,state)
            state={k:r["trace"][-1][k] for k in state}
        if state!=c["station_release"]:
            raise ValueError("Wrong station release")
        original=c["index"]["run"]
        enc.comparison.verify_trace(original,state)
        stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        rows=[]
        case=dict(start=state,segments=rows,baseline_trace_sha256=original["trace_sha256"],
                  baseline=measured(arm,[original],center,radius,start,sweep))
        cases[name]=case
        for i,xyz in enumerate(points):
            row=dict(knot=i+1,goal_m=xyz,run=None,checks=None,status="blocked_predecessor")
            rows.append(row)
            if state is None:
                continue
            if i+1==SEGMENTS:
                target=original["trace"][-1]["reference_q_rad"]
                row["joint_target_source"]="original terminal reference"
            else:
                ik=bc.solve_position(arm,xyz,state["reference_q_rad"],.0001,[4.]*6,70,2700.)
                row.update(ik=ik,joint_target_source="IK seeded by carried reference")
                if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
                    row["status"]="ik_failed"
                    state=None
                    continue
                target=ik["retarget_q_rad"]
            ep=dowel.endpoint(arm,props,stock,target,xyz,design["mass_kg"],dict(donor,payload_kg=p["payload_kg"]))
            row["endpoint"]=ep
            if not ep["eligible"]:
                row["status"]="static_failed"
                state=None
                continue
            r=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,xyz,TICKS,design["inertia_kg_m2"],prep,mass=p["payload_kg"])
            checks,state=advance(r,state,target,p["caps"],design["mass_kg"])
            row.update(run=r,checks=checks,status="passed" if state is not None else "failed")
        case.update(completed=state is not None,terminal_state=state,
                    segmented=measured(arm,[row["run"] for row in rows if row["run"]],center,radius,start,sweep))
    return dict(schema="daedalus.annular_arc_replay.v1",plan=plan,plan_sha256=seal,cases=cases,
                scope="One selected 30 degree index. Both references use joint-space quintics; the new four-knot "
                      "approximation restarts reference speed at each boundary and carries actual state. "
                      "Finite-arc deviations measured at 32 Hz only. No continuous tracking, fixture contact or hardware evidence.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
