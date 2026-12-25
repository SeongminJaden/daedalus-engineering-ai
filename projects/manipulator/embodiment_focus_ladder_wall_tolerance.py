"""Fixed-load wall sensitivity on the archived, nominal focus-ladder drive traces."""
import json
import math
import numpy as np
from . import embodiment_focus_ladder_transfer as ladder
from . import embodiment_lateral_rotor_replay as rotor
from .embodiment_fixture_curvature import loads, tip_response
from .embodiment_fixture_stress import corners

source=ladder.source
SHA="0ef26c34d8b538f6817ffb5c6728d3f1a6a635ce5828e4b507ead5a4e9283f1e"
ARCHIVE=ladder.ARCHIVE.with_name("embodiment-focus-ladder-wall-tolerance-v1.json")
WALLS=(3.4,3.5,3.6)
MIN_WALL_MM=3.4


def samples(run, nominal, inertia):
    if not run or not run.get("trace"):
        return None
    trace=run["trace"]
    if source.digest(trace)!=run["trace_sha256"] or run["plant_inertia_kg_m2"]!=inertia:
        raise ValueError("Invalid archived trace or plant")
    joint,= [i for i,j in enumerate(nominal.actuated_joints()) if j.name=="j2_shoulder"]
    solve=rotor.plant(joint,inertia)
    rows=[]
    for expected in run["beam"]:
        tick,side=expected["tick"],expected["side"]
        record=trace[tick]
        index=tick-1 if side=="incoming" else tick
        if side not in ("incoming","outgoing") or index<0 or record["tick"]!=tick:
            raise ValueError("Invalid archived load sample")
        q,v,tau=map(np.asarray,(record["q_rad"],record["qd_rad_s"],trace[index]["command"]["applied_nm"]))
        acc=solve(nominal,q,v,tau,2700.)
        load=loads(nominal,q,v,acc,.125,[0.,0.,0.])
        rows.append((expected,load))
    return rows


def response(arm,beam,load):
    stress=corners(arm.link("forearm"),load["total_root_force_n"],load["total_root_moment_nm"])
    _,disp=tip_response(beam["length_m"],beam["ei_y_nm2"],beam["ei_z_nm2"],load)
    return max(map(abs,stress.values())),float(np.linalg.norm(disp))


def screen(legs,budgets):
    gauges={}
    for wall in WALLS:
        metrics=[leg["gauges"][str(wall)] for leg in legs if leg.get("gauges")]
        complete=len(metrics)==len(legs) and bool(legs)
        worst_stress=max((r["stress"]["stress_pa"] for r in metrics),default=None)
        mass=max((r["combined_mass_kg"] for r in metrics),default=None)
        passed=(all(r["wall_floor_pass"] and r["displacement_pass"] and r["stock_gap_lower_mm"]>0 for r in metrics)
                and (mass is None or mass<=budgets["mass_kg"]) and (worst_stress is None or worst_stress<=budgets["stress_pa"]))
        gauges[str(wall)]=dict(required=len(legs),observed=len(metrics),peak_observed_stress_pa=worst_stress,
                               combined_mass_kg=mass,status="failed" if not passed else "passed" if complete else "unassessed")
    statuses={r["status"] for r in gauges.values()}
    return dict(gauges=gauges,structural_status="failed" if "failed" in statuses else
                "unassessed" if "unassessed" in statuses else "passed",variant_torque_feasibility=None)


def audit():
    parent=source.radial.previous.pinned(ladder.ARCHIVE,SHA)
    spec=source.radial.previous.pinned(ladder.PROTOCOL,parent["protocol_sha256"])
    if spec["payload_kg"]!=rotor.loaded.MASS or spec["payload_kg"]!=.125:
        raise ValueError("Payload mismatch")
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    geometry=source.transfer.wall
    arms={w:geometry.section_arm(donor,(40,80,w)) for w in WALLS}
    props={w:geometry.properties(a) for w,a in arms.items()}
    nominal=arms[3.5]
    if props[3.5]["design_sha256"]!=parent["design_sha256"]:
        raise ValueError("Nominal arm mismatch")
    measure={w:ladder.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(a) for w,a in arms.items()}
    cases={}
    for drive,c in parent["task"]["cases"].items():
        legs=[]
        for leg in c["modes"]["adapted"]["legs"]:
            run=(leg["outcome"] or {}).get("run")
            fixed=samples(run,nominal,c["rotor_inertia_kg_m2"])
            entry=dict(goal_m=leg["goal_m"],parent_status=leg["status"],trace_sha256=run["trace_sha256"] if run else None,
                       stock_sha256=run["stock_sha256"] if run else None,gauges=None)
            legs.append(entry)
            if not fixed:
                continue
            entry["load_count"]=len(fixed)
            entry["load_sha256"]=source.digest([[r["tick"],r["side"],load] for r,load in fixed])
            entry["gauges"]={}
            for w in WALLS:
                rows=[]
                for expected,load in fixed:
                    stress,disp=response(arms[w],props[w]["beam"],load)
                    if w==3.5 and (not math.isclose(stress,expected["stress_pa"],rel_tol=1e-12) or
                            not math.isclose(disp,expected["displacement_m"],rel_tol=1e-12)):
                        raise ValueError("Reconstructed nominal response differs")
                    rows.append(dict(tick=expected["tick"],side=expected["side"],stress_pa=stress,displacement_m=disp))
                stress=max(rows,key=lambda r:r["stress_pa"])
                disp=max(rows,key=lambda r:r["displacement_m"])
                # New material is at most sqrt(2)*delta from the old shell. Thinning removes material.
                gap_bound=run["min_gap_mm"]-math.sqrt(2)*max(0.,w-3.5)
                spot=measure[w](run["trace"][-1])
                if len(spot["pairs"])!=10 or min(p["distance_mm"] for p in spot["pairs"])+1e-7<gap_bound:
                    raise ValueError("CAD terminal witness below conservative bound")
                entry["gauges"][str(w)]=dict(stress=stress,displacement=disp,stock_gap_lower_mm=gap_bound,
                    terminal_stock=spot,combined_mass_kg=c["mass_kg"]+(props[w]["beam"]["mass_kg"]-props[3.5]["beam"]["mass_kg"]),
                    wall_floor_pass=w>=MIN_WALL_MM,stress_100kpa_pass=stress["stress_pa"]<=100000.,
                    stress_87kpa_pass=stress["stress_pa"]<=87000.,displacement_pass=disp["displacement_m"]<=parent["limits"]["displacement_limit_m"])
        cases[drive]=dict(legs=legs,release_sha256=c["start_sha256"],commissioning_traces=c["commissioning_traces"])
    decisions={}
    for name,scenario in spec["scenarios"].items():
        comparisons={}
        for rule in ("original","pooled"):
            candidate=scenario[rule]
            comparisons[rule]=dict(candidate=candidate,assessment=None if candidate is None else
                screen(cases[candidate.split("/")[0]]["legs"],scenario["budgets"]))
        decisions[name]=comparisons
    return dict(scenario_comparisons=decisions,schema="daedalus.focus_ladder_wall_tolerance.v1",source_sha256=SHA,
                sealed_choices=spec["scenarios"],minimum_illustrative_wall_mm=MIN_WALL_MM,
                geometry={str(w):p for w,p in props.items()},gauge_points_mm=WALLS,
                policy_sha256=parent["policy_sha256"],task_sha256=parent["task"]["task_sha256"],cases=cases,
                variant_dynamics=None,variant_torque=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
