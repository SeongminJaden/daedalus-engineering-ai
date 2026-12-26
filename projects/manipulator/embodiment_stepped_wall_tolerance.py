"""Sample inward wall deviations on the recorded two-payload stepped-fixture kinematics."""
import json
import math
import numpy as np

from . import embodiment_stepped_datum_two_load as paired

source,prep=paired.source,paired.prep
SHA="3cec693c18e957c3073d4c3d4437a1b0f3a0be784566224a6aedebc00753f533"
ARCHIVE=paired.ARCHIVE.with_name("embodiment-stepped-wall-tolerance-v1.json")
DELTAS_MM=(-.1,0.,.1)


def response(leg,load,nom,arms,properties,shoulder,elbow,inertia):
    run=leg["run"]
    if leg["status"]!="passed":
        return dict(source_status=leg["status"],trace_sha256=run["trace_sha256"] if run else None,variants=None)
    if source.digest(run["trace"])!=run["trace_sha256"] or not all(leg["gates"].values()):
        raise ValueError("Unverified donor trace")
    solve=paired.loaded_trial.payload.plant(shoulder,inertia,load)
    beam=prep.loaded.replay.SCHEDULE.parent.beam.beam
    traces=run["trace"]
    variants={key:{} for key in arms}
    for observed in run["beam"]:
        tick,side=observed["tick"],observed["side"]
        if side not in ("incoming","outgoing"):
            raise ValueError("Unrecognized load side")
        q,v=map(np.asarray,(traces[tick]["q_rad"],traces[tick]["qd_rad_s"]))
        applied=np.asarray(traces[tick-int(side=="incoming")]["command"]["applied_nm"])
        a=solve(arms[nom],q,v,applied,2700.)
        for wall,arm in arms.items():
            rigid=prep.loaded.payload.torque(arm,q,v,a,load)
            tau=prep.transfer.controller.compensate(rigid,a,shoulder,inertia)
            b=beam.response(arm,properties[wall]["beam"],(q,v,a),load,tau,elbow)
            metrics=dict(stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"],
                         requested_nm=float(np.max(np.abs(tau))))
            if wall==nom and (not np.allclose(tau,applied,atol=1e-10,rtol=0) or
                    any(not math.isclose(metrics[k],observed[k],rel_tol=1e-12) for k in ("stress_pa","displacement_m"))):
                raise ValueError("Nominal mechanical reconstruction failed")
            peaks=variants[wall]
            for k,value in metrics.items():
                if k not in peaks or value>peaks[k]["value"]:
                    peaks[k]=dict(value=value,tick=tick,side=side)
    for wall,peaks in variants.items():
        peaks["gap_lower_mm"]=run["min_gap_mm"]-math.sqrt(2)*max(0,wall-nom)
    return dict(source_status=leg["status"],goal_m=leg["goal_m"],trace_sha256=run["trace_sha256"],
                donor_tracking_m=traces[-1]["error_m"],sample_count=len(run["beam"]),variants=variants)


def screen(rows,wall,mass,caps,limits):
    failed=[]
    missing=[]
    if mass>caps["mass_kg"]:
        failed.append("mass_kg")
    for load in ("125","150"):
        for i in range(3):
            key=f"{load}g/mark{i+1}"
            row=rows.get(load,{}).get(str(i))
            if not row or row["variants"] is None:
                missing.append(key)
                if row and row["source_status"]!="unassessed":
                    failed.append(key+"/"+row["source_status"])
                continue
            peaks=row["variants"][wall]
            checks=dict(requested_nm=peaks["requested_nm"]["value"]<=caps["requested_nm"],
                        stress_pa=peaks["stress_pa"]["value"]<=caps["stress_pa"],
                        donor_tracking= row["donor_tracking_m"]<=caps["tracking_m"],
                        displacement_m=peaks["displacement_m"]["value"]<=limits["displacement_limit_m"],
                        gap=peaks["gap_lower_mm"]>0)
            failed.extend(key+"/"+k for k,ok in checks.items() if not ok)
    return dict(status="failed" if failed else "unassessed" if missing else "passed",failures=failed,missing=missing)


def audit():
    pin=source.radial.previous.pinned
    low=pin(paired.ARCHIVE,SHA)
    high=pin(paired.heavy.ARCHIVE,low["source_150g_sha256"])
    keyed=pin(paired.previous.ARCHIVE,paired.coverage.study.SHA)
    _,bindings,seal=paired.heavy.freeze()
    inertia=keyed["identities"][paired.trial.SPEC["drive"]]["inertia_kg_m2"]
    if (low["original_seal_sha256"]!=seal or high["bindings"]!=bindings or low["bindings"]!=bindings
            or low["limits"]!=high["limits"] or low["model_sha256"]!=high["model_sha256"]):
        raise ValueError("Changed decision or simulation lineage")
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    shoulder,=[i for i,j in enumerate(donor.actuated_joints()) if j.name=="j2_shoulder"]
    elbow,=[i for i,j in enumerate(donor.actuated_joints()) if j.child=="forearm"]
    gauges={}
    for name,case in low["cases"].items():
        nom=float(name)
        arms={round(nom+d,1):source.transfer.wall.section_arm(donor,(40,80,round(nom+d,1))) for d in DELTAS_MM}
        props={wall:source.transfer.wall.properties(arm) for wall,arm in arms.items()}
        if props[nom]["design_sha256"]!=case["design_sha256"] or case["design_sha256"]!=high["cases"][name]["design_sha256"]:
            raise ValueError("Nominal assembly mismatch")
        rows={}
        for grams,report in ((125,low),(150,high)):
            run=report["cases"][name]
            if report["task"]["payload_kg"]!=grams/1000 or report["task"]["datums_mm"]!=paired.TASK["datums_mm"]:
                raise ValueError("Different load or goal roster")
            rows[str(grams)]={str(i):response(leg,grams/1000,nom,arms,props,shoulder,elbow,inertia)
                              for i,leg in enumerate(run["marks"])}
        variants={wall:dict(geometry_sha256=p["design_sha256"],mass_kg=case["mass_kg"]+
                (p["beam"]["mass_kg"]-props[nom]["beam"]["mass_kg"]),properties=p) for wall,p in props.items()}
        gauges[name]=dict(variants=variants,marks=rows)
    contexts={}
    for label,b in bindings.items():
        outcomes={}
        for name,g in gauges.items():
            screens={wall:screen(g["marks"],wall,v["mass_kg"],b["caps"],low["limits"]) for wall,v in g["variants"].items()}
            statuses={s["status"] for s in screens.values()}
            outcomes[name]=dict(per_wall=screens,status="failed" if "failed" in statuses else "unassessed" if "unassessed" in statuses else "passed")
        w=b["wall"]
        contexts[label]=dict(caps=b["caps"],gauges=outcomes,frozen_choice=w,
                             frozen_status=outcomes[w]["status"] if w else "selector_abstained")
    return dict(schema="daedalus.stepped_wall_tolerance.v1",source_125g_sha256=SHA,source_150g_sha256=low["source_150g_sha256"],
                policy_sha256=low["model_sha256"],decision_seal_sha256=seal,wall_offsets_mm=DELTAS_MM,
                original_limits=low["limits"],gauges=gauges,contexts=contexts,perturbed_closed_loop=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
