"""One missing 72-tick rollout at the lower endpoint of a discrete wall tolerance."""
import json
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_micrometer_intermediate_clock as clock
from . import embodiment_continuation_episode_panel as panel

io=clock.prior.strip.io
FIELDS=("q_rad","qd_rad_s","reference_q_rad")


def decision(rows, walls, stress, torque):
    verdicts={}
    for wall in walls:
        row=rows.get(wall)
        if row is None or row["route_native_pass"] is None:
            verdicts[wall]="unknown"
        elif row["route_native_pass"] and row["peak_stress_pa"]<=stress and row["peak_torque_nm"]<=torque:
            verdicts[wall]="pass"
        else:
            verdicts[wall]="fail"
    group="fail" if "fail" in verdicts.values() else "unknown" if "unknown" in verdicts.values() else "pass"
    return dict(required_walls_mm=walls,stress_pa=stress,torque_nm=torque,per_wall=verdicts,status=group)


def audit():
    chain,upper,strip=map(io.pinned,(panel.SOURCES["chain"],panel.SOURCES["72"],clock.prior.selection.NEXT))
    adapter=io.pinned(clock.prior.strip.SOURCE)
    p=strip["protocol"]
    e=chain["evidence"]
    if (io.digest(p)!=strip["protocol_sha256"] or upper["ticks"]!=72 or upper["payload_kg"]!=p["payload_kg"]
            or upper["goal_m"]!=p["selected_goal_m"] or upper["model"]!=e["models"]["isotropic"]
            or p["models"][1]!=upper["model"] or p["rates_hz"]!=[32,256]):
        raise ValueError("Different route or policy")
    results={}
    lower_run=lower_forecast=None
    for w in ("3.59","3.61"):
        design=e["designs"][w]
        legs=design["policies"][upper["model"]]
        ident=design["identity"]
        row,=(r for r in strip["rows"] if r["start"]["identity"]==ident)
        prev,=(r["adapted"] for r in adapter["route"] if r["start"]["identity"]==ident)
        pred=prev["run"]
        state={k:pred["trace"][-1][k] for k in FIELDS}
        method=row["methods"]["isotropic"]
        old=row["executions"][method["execution"]]
        if (io.digest(pred["trace"])!=legs["high"]["trace"] or not prev["assessment"]["passed"]
                or not all(pred["checks"].values()) or any(old["run"]["trace"][0][k]!=v for k,v in state.items())
                or io.digest(state)!=row["start"]["release_sha256"] or old["action"]!=method["action"]
                or old["run"]["trace_sha256"]!=legs["strip"]["trace"]):
            raise ValueError("Discontinuous predecessor or different policy action")
        if w=="3.61":
            run=upper["run"]
            if (upper["start"]!=row["start"] or upper["action"]!=old["action"] or upper["end_q_rad"]!=old["ik"]["retarget_q_rad"]
                    or io.digest(run["trace"])!=run["trace_sha256"]):
                raise ValueError("Different upper control")
            native=upper["assessment"]["passed"]
        else:
            bc,wall=cap.sim.source.radial.bc,cap.sim.source.transfer.wall
            arm=wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.59))
            end=old["ik"]["retarget_q_rad"]
            if (wall.properties(arm)["design_sha256"]!=ident["arm_sha256"]
                    or clock.forecast(arm,state,end,ident,p,64)!=old["forecast"]):
                raise ValueError("Incorrect variant or forecast")
            lower_forecast=clock.forecast(arm,state,end,ident,p,72)
            run=native=None
            if lower_forecast["allow"]:
                *_,donor,prep=clock.prior.strip.relay.socket.previous.registry()
                stock=cap.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                run=cap.loaded.movement(arm,arm,stock,state,end,p["selected_goal_m"],72,ident["inertia_kg_m2"],prep,mass=p["payload_kg"])
                native=cap.parent.replay.guide.mark(p["selected_goal_m"],method["status"],lower_forecast,run,dict(donor,identity=ident,release=state))["passed"]
            lower_run=run
        if run and (run["ticks"]!=72 or run["trace"][0]!=old["run"]["trace"][0]):
            raise ValueError("Unmatched clock or starting command")
        prefix=[legs[k] for k in ("lattice","high")]
        results[w]=dict(identity=ident,start=row["start"],prefix_traces=[r["trace"] for r in prefix],
                action=method["action"],suffix_trace=run["trace_sha256"] if run else None,
                route_native_pass=(native and all(run["checks"].values()) and all(r["passed"] for r in prefix)) if run else None,
                peak_stress_pa=max(run["stress_pa"],*(r["measured"]["stress_pa"] for r in prefix)) if run else None,
                peak_torque_nm=max(run["peak_requested_nm"],*(r["measured"]["requested_nm"] for r in prefix)) if run else None)
    pair=list(results)
    return dict(schema="daedalus.micrometer_wall_pair.v1",sources=dict((panel.SOURCES["chain"],panel.SOURCES["72"],clock.prior.selection.NEXT,clock.prior.strip.SOURCE)),
                goal_m=p["selected_goal_m"],model=upper["model"],payload_kg=p["payload_kg"],ticks=[64,64,72],
                samples=results,lower_forecast=lower_forecast,lower_run=lower_run,
                decisions=dict(registered=decision(results,pair,92000,3.7),joint_reserve=decision(results,pair,91500,3.58),
                               torque_reserve=decision(results,pair,92000,3.58),with_center=decision(results,["3.59","3.60","3.61"],92000,3.7)),
                scope="Discrete endpoint screen for 3.60 mm nominal ±0.01 mm, same 150 g task and frozen model, "
                "design-specific achieved starts and IK, reused development fixture. Center and intermediate gauges "
                "unobserved on this route. No claims about continuous tolerances, manufacturing process or hardware.")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
