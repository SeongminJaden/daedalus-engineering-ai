"""Pareto comparison of paired wall/estimator designs over two observed encoder origins."""
import json
import math

from . import embodiment_riser_bracket_wall_phase as phase

SOURCES = {
    "embodiment-riser-bracket-phase-v1.json":"b52151f8d73578ef04c9f4ade9f8e4b777e013391caea650388a651e5b9b7907",
    "embodiment-riser-bracket-wall-phase-v1.json":"c38f721f30fecc90f9b07c756c9440bb4628662948cd4856838f1d5ed88a9169",
    "embodiment-riser-bracket-wall-v1.json":"548946948e8dba084c38e1452d33e5e01c4ef1be8c23c5a6a90907742e1e7dc0",
}
ORIGINS = {"half":.5,"zero":0.}
OBJECTIVES = ("terminal_position_m","terminal_angle_rad","tracking_rms_m","peak_displacement_m")


def summarize(name, walls, mass, cases, limits):
    reasons = []
    rows = []
    if not math.isfinite(mass) or mass<=0 or mass>limits["mass_cap_kg"]:
        reasons.append("forearm_mass")
    for label, origin in ORIGINS.items():
        case = cases.get(label)
        if not case:
            reasons.append(label+":missing_case")
            continue
        out = case["outcome"]
        rigid = out["rigid"]
        endpoint = rigid.get("endpoint") or {}
        vals = [endpoint.get("position_norm_m"),endpoint.get("angle_rad"),rigid.get("transfer_rms_m"),out.get("peak_displacement_m")]
        margin = rigid.get("minimum_requested_torque_margin_nm")
        if any(v is None or not math.isfinite(v) or v<0 for v in vals) or margin is None or not math.isfinite(margin):
            reasons.append(label+":incomplete_metrics")
            continue
        passed = dict(completed=rigid["completed"],dwell=rigid["dwell_pass"],tracking=vals[2]<=limits["tracking_cap_m"],
                      displacement=vals[3]<=limits["displacement_limit_m"],support=out["support_headroom_nm_rad"]>=limits["required_margin_nm_rad"],
                      actuator=margin>=0 and rigid["clip_count"]==0,travel=rigid["travel"]["rad"]>=0)
        reasons.extend(label+":"+k for k in set(out["failure_reasons"]).union(k for k,p in passed.items() if not p))
        if out["status"]!="pass" and not out["failure_reasons"]:
            reasons.append(label+":archived_status")
        rows.append(dict(velocity_phase=origin,pose_sha256=out["pose_sha256"],minimum_torque_margin_nm=margin,
                         **dict(zip(OBJECTIVES,vals,strict=True))))
    worst = {}
    if len(rows)==len(ORIGINS):
        for key in OBJECTIVES:
            extreme=max(r[key] for r in rows)
            worst[key]=dict(value=extreme,velocity_phases=[r["velocity_phase"] for r in rows if r[key]==extreme])
    return dict(design=name,model_walls_mm=walls,forearm_mass_kg=mass,mass_margin_kg=limits["mass_cap_kg"]-mass,
                phase_cases=rows,eligible=not reasons,failure_reasons=sorted(set(reasons)),worst_observed=worst)


def rank(designs):
    eligible=[d for d in designs if d["eligible"]]
    for d in designs:
        d["dominated_by"]=[]
        d["objective_ranks"]={}
        d["nondominated"]=False
        if not d["eligible"]:
            continue
        v=[d["worst_observed"][k]["value"] for k in OBJECTIVES]
        for k,val in zip(OBJECTIVES,v,strict=True):
            d["objective_ranks"][k]=1+sum(other["worst_observed"][k]["value"]<val for other in eligible)
        for other in eligible:
            u=[other["worst_observed"][k]["value"] for k in OBJECTIVES]
            if all(a<=b for a,b in zip(u,v)) and any(a<b for a,b in zip(u,v)):
                d["dominated_by"].append(other["design"])
        d["nondominated"]=not d["dominated_by"]
    return [d["design"] for d in designs if d["nondominated"]]


def study():
    fixture=phase.previous.fixed.prior.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    thin,thick,masses=[fixture.load(name,sha) for name,sha in SOURCES.items()]
    if any(d[k]!=thin[k] for d in (thick,masses) for k in ("limits","command_sha256")):
        raise ValueError("Mismatched command or limits")
    if (thin["position_phase"]!=thick["position_phase"] or thin["velocity_step_rad_s"]!=thick["velocity_step_rad_s"]
        or thin["physical_payload_kg"]!=thick["physical_payload_kg"] or masses["baseline"]!=thin["half"]
        or masses["sections"][1]["mass_kg"]!=thick["forearm_mass_kg"]):
        raise ValueError("Inconsistent paired evidence or mass source")
    thick_walls=thick["model_walls_mm"]
    thin_walls=dict(plant=5.94,structure=5.94,torque=5.94,predictor=5.92,estimator=5.92)
    if thick_walls!=dict(thin_walls,plant=5.96,structure=5.96,estimator=5.96):
        raise ValueError("Unexpected estimator and wall assignment")
    for k,p in ORIGINS.items():
        if thin[k]["condition"]!=dict(assignment="torque_only",physical_wall_mm=5.94,torque_wall_mm=5.94,
                                      predictor_and_estimator_wall_mm=5.92,velocity_phase=p):
            raise ValueError("Unexpected thin-wall phase or geometry")
    designs=[summarize(name,w,s["mass_kg"],d,thin["limits"]) for name,w,s,d in zip(
        ("wall_594_estimator_592","wall_596_estimator_596"),(thin_walls,thick_walls),masses["sections"],(thin,thick),strict=True)]
    frontier=rank(designs)
    return dict(schema="daedalus.riser_bracket_designs.v1",source_sha256=SOURCES,command_sha256=thin["command_sha256"],
                limits=thin["limits"],physical_payload_kg=thin["physical_payload_kg"],designs=designs,frontier=frontier,
                scope="Four objectives minimized independently at the worst observed origin (0 or 0.5), subject to "
                      "archived sampled checks, forearm mass cap and torque limits. Ties retained. Two paired "
                      "plant/estimator choices on one synthetic path; unobserved sensor phases and hardware unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
