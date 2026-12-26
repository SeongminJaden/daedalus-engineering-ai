"""Select an observed controller/plant pair across two archived 150 g fixtures."""
import hashlib
import json
import math

from . import embodiment_raised_triangle_payload_choice as prior

DIRECTORY = prior.DIRECTORY
ARCHIVE = DIRECTORY / "embodiment-spacer-stepped-design-choice-v1.json"
PINS = {
    "spacer-grid-protocol": "7d6a7e0a4e5757010933ba362096080a6ba55605010da7c3a7f4c30b36a17162",
    "stepped-corrected-transfer": "094443b6eaf9d2ce0dcc50c814d99910d5fbd7b1a3587e897900657470051947",
    "stepped-corrected-route": "c928da7964b0abd6db3014c7931996d40241f5a516352dbceea4a6016a004519",
    "stepped-datum-frontier-transfer": "d5f565cec7c1ee8737d93434c70ae9d57517b43dbd7bfaaa046747d2ade5f7f7",
    "raised-triangle-loaded": prior.PINS["raised-triangle-loaded"],
    "saddle-clip-transfer": "e50c3fdf3219a71bfa0cfb276f669b687f61ea25222cd21773a580734466779d",
}
CONTEXTS = dict(prior.CONTEXTS, structural_88kpa=dict(prior.REGISTERED, stress_pa=88000.))
REQUIRED = ("keyed/0","keyed/1","stepped/0","stepped/1","stepped/2","spacer/0","spacer/1")
METRICS = ("requested_nm","stress_pa","tracking_m")


def load(name):
    raw=(DIRECTORY/f"embodiment-{name}-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError("Source digest mismatch: "+name)
    return json.loads(raw)


def observe(leg,start,ticks,gates):
    if leg["start"]!=start:
        raise ValueError("Handoff identity mismatch")
    status=leg["status"]
    run=leg["run"]
    record=dict(status=status,goal_m=leg["goal_m"],start_sha256=prior.fixture.digest(start),
                trace_sha256=None,metrics=None)
    if run is None:
        if status=="passed":
            raise ValueError("Unobserved success")
        return record,None
    trace=run["trace"]
    state=lambda row: {k:row[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    if (prior.fixture.digest(trace)!=run["trace_sha256"] or state(trace[0])!=start or run["ticks"]!=ticks
        or set(leg["gates"])!=set(gates) or any(run["checks"][g]!=leg["gates"][g] for g in gates)
        or (status=="passed")!=all(leg["gates"].values())):
        raise ValueError("Invalid trace, schedule or physical gates")
    record.update(trace_sha256=run["trace_sha256"],metrics=dict(requested_nm=run["peak_requested_nm"],
                  stress_pa=run["stress_pa"],tracking_m=trace[-1]["error_m"]))
    return record,state(trace[-1]) if status=="passed" else None


def assess(candidate,caps,required=REQUIRED):
    missing=[]
    failed=[]
    peaks={}
    witnesses={}
    mass=candidate.get("mass_kg")
    if mass is None or not math.isfinite(mass):
        missing.append("mass_kg")
    else:
        peaks["mass_kg"]=mass
        witnesses["mass_kg"]="forearm_plus_drive"
    for key in required:
        row=candidate["rows"].get(key)
        if row is None or row["metrics"] is None:
            missing.append(key if row is None else key+"/"+row["status"])
            continue
        if row["status"]!="passed":
            failed.append(key+"/"+row["status"])
        for metric in METRICS:
            value=row["metrics"].get(metric)
            if value is None or not math.isfinite(value):
                missing.append(key+"/"+metric)
            elif metric not in peaks or value>peaks[metric]:
                peaks[metric]=value
                witnesses[metric]=key
    margins={k:cap-peaks[k] if k in peaks else None for k,cap in caps.items()}
    failed.extend(k for k,v in margins.items() if v is not None and v<0)
    return dict(status="failed" if failed else "unknown" if missing else "feasible",missing=missing,
                failed=failed,observed_peaks=peaks,witnesses=witnesses,observed_margins=margins)


def choose(candidates,caps,required=REQUIRED):
    scores={w:assess(c,caps,required) for w,c in candidates.items()}
    eligible=[w for w in scores if scores[w]["status"]=="feasible"]
    return dict(caps=caps,scores=scores,eligible=eligible,
                choice=min(eligible,key=lambda w:(candidates[w]["mass_kg"],w),default=None))


def audit():
    spacer=load("spacer-grid-protocol")
    transfer=load("stepped-corrected-transfer")
    route=load("stepped-corrected-route")
    original=load("stepped-datum-frontier-transfer")
    loaded=load("raised-triangle-loaded")
    saddle=load("saddle-clip-transfer")
    if (spacer["previous_fixture_sha256"]!=PINS["stepped-corrected-transfer"]
        or spacer["prior_excluded_fixture_sha256"]!=PINS["saddle-clip-transfer"]
        or transfer["route_sha256"]!=PINS["stepped-corrected-route"]
        or transfer["original_fixture_sha256"]!=PINS["stepped-datum-frontier-transfer"]
        or route["nominal_approach_sha256"]!=PINS["raised-triangle-loaded"]
        or spacer["model_sha256"]!=transfer["frozen_policy_sha256"] or spacer["model_sha256"]!=original["model_sha256"]
        or spacer["limits"]!=transfer["limits"] or spacer["payload_kg"]!=original["task"]["payload_kg"]
        or spacer["corrected_release_sha256"]!=route["commissioning_sha256"]):
        raise ValueError("Cross-family evidence or controller mismatch")
    candidates={}
    for w,out in spacer["outcomes"].items():
        thin=w=="3.9"
        design=transfer["actual_design_sha256" if thin else "nominal_design_sha256"]
        keyed=route["legs"][:2] if thin else loaded["routes"][w]["approach"]
        if (out["design_sha256"]!=design or keyed[0]["start"]!=out["release"]
            or saddle["outcomes"][w]["release"]!=out["release"]):
            raise ValueError("Cross-family geometry or release mismatch")
        rows={}
        state=out["release"]
        for i,leg in enumerate(keyed):
            rows[f"keyed/{i}"],state=observe(leg,state,24,spacer["task_gates"])
        for i,xyz in enumerate(original["task"]["datums_mm"]):
            leg=(route["legs"][2] if i==transfer["prior_site"] else transfer["marks"][str(i)]) if thin else original["cases"][w]["marks"][i]
            if leg["goal_m"]!=[v/1000 for v in xyz]:
                raise ValueError("Wrong stepped site")
            rows[f"stepped/{i}"],_=observe(leg,state,16,spacer["task_gates"])
        state=out["release"]
        for i,(leg,xyz) in enumerate(zip(out["legs"],spacer["task"]["goals_mm"],strict=True)):
            if leg["goal_m"]!=[v/1000 for v in xyz]:
                raise ValueError("Wrong spacer site")
            rows[f"spacer/{i}"],state=observe(leg,state,16,spacer["task_gates"])
        state=out["release"]
        for i,leg in enumerate(saddle["outcomes"][w]["legs"]):
            rows[f"saddle/{i}"],state=observe(leg,state,16,spacer["task_gates"])
        candidates[w]=dict(design_sha256=design, release_sha256=prior.fixture.digest(out["release"]),
                           mass_kg=transfer["mass_kg" if thin else "nominal_mass_kg"], rows=rows,
                           controller="nominal plus gravity correction" if thin else "nominal",
                           saddle_statuses=[leg["status"] for leg in saddle["outcomes"][w]["legs"]])
    return dict(schema="daedalus.spacer_stepped_design_choice.v1",pins=PINS,
                policy_sha256=spacer["model_sha256"],controller_model_sha256=spacer["controller_model_sha256"],
                payload_kg=spacer["payload_kg"],limits=spacer["limits"],required=REQUIRED,candidates=candidates,
                selected_spacer_pair=spacer["task"]["goals_mm"],
                unexecuted_spacer_pairs=[dict(pair_mm=r["pair_mm"],eligible_geometry=r["eligible"],physical=None)
                                        for r in spacer["roster"] if r["pair_mm"]!=spacer["task"]["goals_mm"]],
                scenarios={name:choose(candidates,caps) for name,caps in CONTEXTS.items()},
                broader_coverage_control=choose(candidates,prior.REGISTERED,REQUIRED+("saddle/0","saddle/1")))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
