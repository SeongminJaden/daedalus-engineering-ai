"""Compare known and selected controllers on the identical stopped calibration route."""
from functools import partial
import json
import numpy as np
from core.assembly import gravity_vector,joint_torques
from . import embodiment_behavior_clone_selected_task as selected
from . import embodiment_behavior_clone_combined_hold as gate

fb,access=selected.fb,selected.access
SOURCE="embodiment-behavior-clone-selected-task-v1.json"
SOURCE_SHA="21cb685e564b438e5e943aa183a5aea9f1ddfc0975937cbbbc2150f52a3b04c0"
KNOWN="embodiment-behavior-clone-stopped-task-v1.json"
KNOWN_SHA="b3f075b030db1216ae90ec37e17e6abea91e66245203b766ea7e7c56f6e12dbf"


def known_three(control):
    thin=selected.comparison.thin
    plan=fb.dynamics.load(gate.leg.SOURCE,gate.leg.SOURCE_SHA)
    _,_,design,_,_,arm,key=access.loaded.model.source.matched.inputs()
    if control["plant_sha256"]!=key or plan["ranked_pairs"][0]["stop_cost"]["segment_ticks"]!=[82,51]:
        raise ValueError("Changed design or stopped route")
    start,middle,goal=(np.asarray(plan["poses"][str(i)]["q_rad"]) for i in (0,60,96))
    zero=np.zeros(arm.dof)
    stand=np.asarray(design["policies"]["learned"]["knots"][0]["q_rad"])
    rho=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(arm.link("base_column"),rho)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    def phase(state,refs,hold=False):
        return access.loaded.simulate(arm,state,refs,delta,solve,stand,hold,controller_payload_kg=.25)
    def motion(a,b,n):
        return [fb.dynamics.quintic(a,b,i/n,n/48) for i in range(n+1)]
    state,first=phase((start,zero),motion(start,middle,82))
    out=dict(first_leg=first,task=None,summary=None)
    if first["termination"]!="complete":
        return out
    poses,commands=[],[]
    for tick in range(73):
        p=gate.leg.observe(arm,state,middle)
        poses.append(dict(position_error_m=p["position_error_m"],tcp_speed_m_s=p["tcp_speed_m_s"]))
        firsts=gate.windows(poses,commands,.001)
        if firsts["combined"] is not None or tick==72:
            break
        q,v=state
        req=access.loaded.payload.torque(arm,q,v,fb.KP*(middle-q)-fb.KD*v,None,delta=delta,payload_kg=.25)
        static=joint_torques(arm,q,rho,tip_force_n=.25*gravity_vector())
        state,step=phase(state,[(middle,zero,zero)]*2)
        commands.append(dict(channel_residual_nm=(np.clip(req,-10.,10.)-static)[1:3].tolist(),
                             clipped=step["clipped_updates"],clearance=step["clearance"]["observed_sampled_pass"]))
        if step["termination"]!="complete":
            out.update(first_hold_failure=step)
            return out
    out.update(first_hold=dict(poses=poses,commands=commands,firsts=firsts))
    if firsts["combined"] is None:
        return out
    state,second=phase(state,motion(middle,goal,51))
    out["second_leg"]=second
    if second["termination"]!="complete":
        return out
    state,hold=phase(state,[(goal,zero,zero)]*73,True)
    out["final_hold"]=hold
    if hold["termination"]!="confirmed":
        return out
    out["task_release_state"]=access.bracket.snapshot(state)
    _,task=thin.matched.control.run_task(state,.25,key,installed_arm=arm)
    ticks=[82,tick,51,hold["trace"][-1]["tick"],task["trace"][-1]["tick"]]
    out.update(task=task,phase_ticks=ticks,summary=selected.comparison.summary(task,sum(ticks)/48 if task["termination"]=="complete" else None))
    return out


def costs(direct,known,selected_time):
    if None in (direct,known,selected_time):
        return None
    return dict(known_detour_s=known-direct,selection_over_known_route_s=selected_time-known,
                total_extra_s=selected_time-direct)


def study():
    archive=fb.dynamics.load(SOURCE,SOURCE_SHA)
    old=fb.dynamics.load(KNOWN,KNOWN_SHA)
    new=known_three(archive["cases"]["3mm"])
    known={"2mm":old["cases"]["stopped"],"3mm":new["summary"]}
    rows={}
    for label,k in known.items():
        src=archive["cases"][label]
        rows[label]=dict(direct=src["direct"],selected=src["selected"],known_route=k,
            costs=costs(src["direct"]["cycle_s"],k["cycle_s"] if k else None,src["selected"]["cycle_s"]))
    return fb.bc.seal(dict(schema="daedalus.bc_route_cost.v1",source_sha256=SOURCE_SHA,known_2mm_sha256=KNOWN_SHA,
        archived_first_hold_failure="midpoint integral controller timed out after 72 ticks on both plants before extension",
        known_three_replay=new,cases=rows,scope="Same 82/51 update route, intermediate position/speed and command "
        "residual qualification, final kinematic dwell and frozen task. Selected-arm command residuals were "
        "verified at its kinematic release. Timing differences include controller and hold policy effects, "
        "not computation time for identification. Acquisition, switching and hardware latency unmeasured."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
