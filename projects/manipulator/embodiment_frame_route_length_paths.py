"""Matched geometric paths for the emitted frame-policy commands across two arm lengths."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_ceramic_continuation as route

LAST=("embodiment-frame-ceramic-continuation-v1.json","ac2c2e891e97eca947504590996aa5627a6546362edc0643aad0963258ba1d14")
io=route.io
N=8


def fraction_grid():
    return tuple(i/N for i in range(N+1))


def commands(prefix,last,donor):
    state=prefix["initial"]
    out=[]
    for index,leg in enumerate([*prefix["legs"],last]):
        keys={v["execution"] for v in leg["decisions"].values()}
        if len(keys)!=1 or any(v["status"]!="passed" for v in leg["decisions"].values()):
            raise ValueError("Missing common issued and passing route")
        w=leg["runs"][keys.pop()]
        run=w["run"]
        checks,end=route.seq.handoff(run,state,donor["identity"],donor["caps"])
        if not end or checks!=w["checks"] or end!=w["end"] or state!=w["start"]:
            raise ValueError("Discontinuous observed short route")
        out.append(dict(mark=index+1,goal_m=leg["goal_m"],command_m=w["command_m"],start_sha256=io.digest(state),
                  achieved_sha256=io.digest(end),trace_sha256=run["trace_sha256"],peak_nm=run["peak_requested_nm"],
                  peak_stress_pa=run["stress_pa"],error_m=run["trace"][-1]["error_m"]))
        state=end
    return out


def status(mass,cap,static_pass,dynamics):
    if mass>cap or static_pass is False or dynamics is False:
        return "ineligible"
    return "eligible" if static_pass is True and dynamics is True else "unknown"


def audit():
    last,prefix,donor,old=[io.pinned(s) for s in (LAST,route.PREFIX,route.seq.prior.replay.source.NOMINAL,route.seq.prior.static.FIXTURE)]
    if (last["sources"].get(route.PREFIX[0])!=route.PREFIX[1] or last["caps"]!=donor["caps"]
            or prefix["initial"]!=donor["release"] or last["model"]!=prefix["model"] or
            prefix["design"]!=donor["identity"] or last["payload_kg"]!=donor["payload_kg"]):
        raise ValueError("Different model, design, load or route")
    motions=commands(prefix,last,donor)
    source=route.seq.prior.static.dowel
    bc,geo=source.sim.source.radial.bc,source.sim.source.transfer.wall
    cases={}
    for name,change in source.LENGTHS:
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),change),tuple(donor["section_mm"]))
        props=geo.properties(arm)
        control,=(c for c in old["cases"] if c["length_case"]==name)
        if props["design_sha256"]!=control["design_sha256"]:
            raise ValueError("Geometry identity mismatch")
        mass=control["modeled_mass_kg"]
        q0=np.asarray(prefix["initial"]["q_rad"])
        elbow,=(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
        stock=source.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        legs=[]
        prior_endpoint=None
        for motion in motions:
            if q0 is None:
                legs.append(dict(status="blocked_ik",samples=[]))
                continue
            ik=bc.solve_position(arm,motion["command_m"],q0.tolist(),.0001,[4.]*6,70,2700.)
            if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
                legs.append(dict(status="ik_failed",ik=ik,samples=[]))
                q0=None
                continue
            q1=np.asarray(ik["retarget_q_rad"])
            samples=[]
            for i,f in enumerate(fraction_grid()):
                if i==0 and prior_endpoint is not None:
                    samples.append(prior_endpoint)
                    continue
                q=q0+(q1-q0)*f if 0<f<1 else (q0 if i==0 else q1)
                load=source.static_at(arm,props["beam"],elbow,q,donor["payload_kg"])
                pairs=stock(dict(tick=i,q_rad=q.tolist()))["pairs"]
                checks=dict(travel=bool(arm.within_limits(q,tol=0)),holding=load["torque_nm"]<=donor["caps"]["requested_torque_nm"],
                            stress=load["stress_pa"]<=donor["caps"]["stress_pa"],displacement=load["displacement_m"]<=donor["limits"]["displacement_limit_m"],
                            stock=len(pairs)==10 and all(p["status"]=="positive_gap" for p in pairs))
                samples.append(dict(q_rad=q.tolist(),checks=checks,holding_nm=load["torque_nm"],stress_pa=load["stress_pa"],
                                    displacement_m=load["displacement_m"],min_gap_mm=min(p["distance_mm"] for p in pairs),
                                    stock_sha256=io.digest(pairs)))
            error=math.dist(forward_kinematics(arm,q1).tool_position(),motion["goal_m"])
            passed=all(all(s["checks"].values()) for s in samples) and error<=.0001
            legs.append(dict(status="passed" if passed else "failed",ik=ik,samples=samples,goal_error_m=error))
            prior_endpoint=samples[-1]
            q0=q1
        static_pass=all(leg["status"]=="passed" for leg in legs)
        dynamic=True if name=="short" else None
        cases[name]=dict(design=props["design_sha256"],mass_kg=mass,legs=legs,sampled_path_pass=static_pass,mass_pass=mass<=donor["caps"]["mass_kg"],
                         observed_dynamic_pass=dynamic,observed_traces=[m["trace_sha256"] for m in motions] if dynamic else None,
                         joint_decision=status(mass,donor["caps"]["mass_kg"],static_pass,dynamic))
    return dict(schema="daedalus.frame_route_length_paths.v1",sources=dict((LAST,route.PREFIX,route.seq.prior.replay.source.NOMINAL,route.seq.prior.static.FIXTURE)),
                model=last["model"],motions=motions,caps=donor["caps"],payload_kg=donor["payload_kg"],fractions=fraction_grid(),cases=cases,
                scope="Same three issued Cartesian commands, one position-IK solve per length/mark from common initial joint seed then own IK endpoint. "
                "Eight equal joint-linear intervals per leg, stationary gravity/beam/stock only. Observed short-arm feedback run is separate. "
                "No nominal policy query, commissioning, dynamics, continuous clearance, orientation/contact or hardware claim.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
