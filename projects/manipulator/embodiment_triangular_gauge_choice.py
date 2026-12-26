"""Compare two inward walls at the achieved triangular-plate states and accelerations."""
import json
import math

import numpy as np

from . import embodiment_triangular_plate_validation as plate

source = plate.source
prep = plate.prep
SHA = "6145bd35d0aca2ec5c7179ed0cf5de7ea53062fda2082b157dda809271b3008a"
ARCHIVE = plate.ARCHIVE.with_name("embodiment-triangular-gauge-choice-v1.json")
WALLS = (3.5, 4.0)
MASS_LIMIT_KG = 1.35


def select(cases, mass, limits):
    rows = list(cases.values())
    if any(row and (row["peak_stress_pa"] > limits["stress_limit_pa"] or
                    row["peak_displacement_m"] > limits["displacement_limit_m"] or
                    row["peak_required_nm"] > limits["torque_cap_nm"] or
                    row["gap_lower_mm"] <= 0) for row in rows) or mass > MASS_LIMIT_KG:
        return "failed"
    if len(rows) != 3 or any(row is None for row in rows):
        return "unassessed"
    return "passed"


def audit():
    parent = source.radial.previous.pinned(plate.ARCHIVE, SHA)
    if parent["development_ticks"]["adapted"] != 24 or parent["protocol"]["payload_kg"] != prep.loaded.MASS:
        raise ValueError("Different clock or payload")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    wall = source.transfer.wall
    arms = {w:wall.section_arm(donor, (40,80,w)) for w in WALLS}
    props = {w:wall.properties(a) for w,a in arms.items()}
    shoulder, = [i for i,j in enumerate(donor.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(donor.actuated_joints()) if j.child == "forearm"]
    beam = prep.loaded.replay.SCHEDULE.parent.beam.beam
    results = {w:{} for w in WALLS}
    inputs = {}
    for site, case in parent["cases"].items():
        ident = case["identity"]
        inertia = ident["inertia_kg_m2"]
        if props[3.5]["design_sha256"] != ident["arm_sha256"] or source.digest(case["start"]) != parent["start_sha256"]:
            raise ValueError("Unmatched design or achieved state")
        choice = case["modes"]["adapted"]
        key = choice["execution_key"]
        inputs[site] = dict(goal_m=case["request"]["goal_xyz"], policy_modes=case["modes"],
                            execution_key=key, trace_sha256=None)
        for w in WALLS:
            results[w][site] = None
        if not key:
            continue
        record = case["executions"][key]
        run = record["extended"]
        if not run:
            continue
        trace = run["trace"]
        if (source.digest(trace) != run["trace_sha256"] or
                source.digest([ident,case["start"],case["request"]["goal_xyz"],choice["decision"]["command_m"]]) != key):
            raise ValueError("Invalid trace or command")
        inputs[site].update(trace_sha256=run["trace_sha256"], source_gates=record["extended_gates"])
        if not all(record["extended_gates"].values()):
            continue
        solve = prep.transfer.prior.plant(shoulder,inertia)
        samples = {w:[] for w in WALLS}
        for observed in run["beam"]:
            tick, side = observed["tick"], observed["side"]
            if side not in ("incoming","outgoing"):
                raise ValueError("Unknown sample")
            row = trace[tick]
            q,v = np.asarray(row["q_rad"]),np.asarray(row["qd_rad_s"])
            applied = np.asarray(trace[tick - int(side=="incoming")]["command"]["applied_nm"])
            acceleration = solve(arms[3.5],q,v,applied,2700.)
            for w,arm in arms.items():
                rigid = prep.loaded.payload.torque(arm,q,v,acceleration,prep.loaded.MASS)
                tau = prep.transfer.controller.compensate(rigid,acceleration,shoulder,inertia)
                b = beam.response(arm,props[w]["beam"],(q,v,acceleration),prep.loaded.MASS,tau,elbow)
                stress,disp = b["peak_stress_pa"],b["tip_displacement_m"]
                if w==3.5 and (not np.allclose(tau,applied,rtol=0,atol=1e-10) or
                        not math.isclose(stress,observed["stress_pa"],rel_tol=1e-12) or
                        not math.isclose(disp,observed["displacement_m"],rel_tol=1e-12)):
                    raise ValueError("Nominal sample parity failed")
                samples[w].append(dict(tick=tick,side=side,required_nm=tau.tolist(),
                                       stress_pa=stress,displacement_m=disp))
        for w in WALLS:
            rows=samples[w]
            results[w][site]=dict(samples=rows,peak_stress_pa=max(r["stress_pa"] for r in rows),
                peak_displacement_m=max(r["displacement_m"] for r in rows),
                peak_required_nm=max(max(map(abs,r["required_nm"])) for r in rows),
                gap_lower_mm=run["min_gap_mm"]-math.sqrt(2)*(w-3.5))
    gauges={}
    for w in WALLS:
        mass=ident["mass_kg"]+props[w]["beam"]["mass_kg"]-props[3.5]["beam"]["mass_kg"]
        gauges[str(w)]=dict(geometry=props[w],combined_mass_kg=mass,cases=results[w],
                            screen=select(results[w],mass,parent["limits"]),
                            closed_loop_source_sha256=SHA if w==3.5 else None)
    eligible=[k for k,g in gauges.items() if g["screen"]=="passed"]
    return dict(schema="daedalus.triangular_gauge_choice.v1",source_sha256=SHA,
                model_sha256=parent["model_sha256"],approach_sha256=parent["approach_sha256"],
                start_sha256=parent["start_sha256"],task_seal_sha256=parent["seal_sha256"],
                inputs=inputs,limits=dict(parent["limits"],combined_mass_kg=MASS_LIMIT_KG),
                gauges=gauges,minimum_mass_eligible=min(eligible,key=lambda k:gauges[k]["combined_mass_kg"],default=None),
                minimum_stress_eligible=min(eligible,key=lambda k:max(r["peak_stress_pa"] for r in gauges[k]["cases"].values()),default=None))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
