"""Approach and execute one previously issued signed index waypoint on paired AK70 designs."""
import json
import math
from . import embodiment_connector_loaded_commission
from . import embodiment_annular_design_screen as screen

fmt,arms=screen.fmt,screen.arms
SOURCE=("embodiment-annular-design-screen-v1.json","81c943cd03e3e85836e2a92a04c72912d500c63fb024ff013f32a8cad678a887")
NAMES=("145.462_mm","125.462_mm")


def first_common(cases):
    rows=[cases[name]["requests"] for name in NAMES]
    found=None
    for a,b in zip(*rows,strict=True):
        keys=("station","direction","radius_m","command_m","waypoint_m","start_id")
        if any(a[k]!=b[k] for k in keys):
            raise ValueError("Different registered query")
        if found is None and a["status"]==b["status"]=="static_pass":
            found=(a,b)
    return found


def execute(start,station,target,goal,design,protocol,move):
    p=protocol
    parent=arms.loaded.enc.cam.seq.prior.replay.source.parent
    state=start
    out=dict(start=start,approach=None,hold=None,station_release=None,index=None,status="blocked_approach")
    for name,ticks in (("approach",64),("hold",16)):
        run=move(state,station["ik"]["retarget_q_rad"],station["world_xyz_m"],ticks)
        gates=parent.commissioning.MOTION_GATES
        if name=="hold":
            gates=(*gates,"terminal_joint","terminal_speed","tracking")
        checks={k:run["checks"][k] for k in gates}
        checks.update(mass=design["mass_kg"]<=p["caps"]["mass_kg"],torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                      stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
        out[name]=dict(checks=checks,run=run)
        state=parent.phase_handoff(run,gates,p["caps"],design["mass_kg"])
        if (state is None)==all(checks.values()):
            raise ValueError("Inconsistent station handoff")
        if state is None:
            out["status"]="blocked_"+name
            return out
    out["station_release"]=state
    run=move(state,target["ik"]["retarget_q_rad"],goal,64)
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_speed","terminal_joint")}
    checks.update(mass=design["mass_kg"]<=p["caps"]["mass_kg"],torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
    if set(checks)!=arms.loaded.choice.panel.GATES:
        raise ValueError("Different index gate roster")
    out.update(index=dict(run=run,checks=checks),status="passed" if all(checks.values()) else "failed_index")
    return out


def report():
    archived=fmt.read(fmt.ROOT,*SOURCE)
    p=archived["plan"]
    if fmt.digest(p)!=archived["plan_sha256"] or p["payload_kg"]!=.110:
        raise ValueError("Different static protocol")
    cases=archived["cases"]
    selected=first_common(cases)
    if selected is None:
        raise ValueError("No shared endpoint passes in authenticated screen")
    r=selected[0]
    plan=dict(source=dict([SOURCE]),parent_plan_sha256=archived["plan_sha256"],policy_sha256=p["policy_sha256"],
              pick="First common endpoint pass in registered request order; no replacement.",
              station=r["station"],direction=r["direction"],radius_m=r["radius_m"],goal_m=r["waypoint_m"],
              issued_delta_m=r["command_m"],rates_hz=[32,256],ticks=[64,16,64],payload_kg=p["payload_kg"],
              caps=p["caps"],limits=p["limits"])
    seal=fmt.digest(plan)
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    prep,nominal,original_doc,short_doc=map(arms.io.pinned,(src.parent.PREP,arms.loaded.source.AK70,arms.short.control.SOURCE,arms.SHORT))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    original=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    smaller,_,_=arms.short.intervention.design_pair(geo,bc,nominal)
    results={}
    for name,arm,doc,row in zip(NAMES,(original,smaller),(original_doc,short_doc),selected,strict=True):
        state=arms.release(doc)
        c=cases[name]
        design=c["design"]
        if (fmt.digest(state)!=c["seed_release_sha256"] or geo.properties(arm)["design_sha256"]!=design["arm_sha256"]
                or design!=doc["plan"]["design"] or p["limits"]!=prep["limits"] or p["caps"]!=doc["plan"]["caps"]):
            raise ValueError("Different commissioning, design or caps")
        station=c["start_witnesses"][row["start_id"]]
        if not all(w["static"]["eligible"] and all(w["static"]["checks"].values()) for w in (station,row["target"])):
            raise ValueError("Invalid static pass")
        stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        def move(s,q,g,ticks):
            run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,s,q,g,ticks,design["inertia_kg_m2"],prep,mass=p["payload_kg"])
            enc.comparison.verify_trace(run,s)
            if run["checks"]["completed"] and (run["trace"][-1]["tick"]!=ticks or math.dist(run["trace"][-1]["reference_q_rad"],q)>1e-12):
                raise ValueError("Wrong waypoint or clock")
            return run
        results[name]=execute(state,station,row["target"],row["waypoint_m"],design,p,move)
    return dict(schema="daedalus.annular_station_index.v1",plan=plan,plan_sha256=seal,cases=results,
                scope="Preissued absolute waypoint from the prescribed ring observation. Servo starts each phase "
                      "at actual q, qd and reference. No policy requery, prescribed circular arc, orientation tracking, "
                      "fixture contact, continuous collision or hardware assessment.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
