"""Unloaded feedback sensitivity to signed two-hold calibration reading errors."""
from concurrent.futures import ProcessPoolExecutor
import json
import math

import numpy as np

from . import embodiment_behavior_clone_bias_calibration as bias
from . import embodiment_behavior_clone_wall_feedback as matched

fb=matched.fb
FIT="embodiment-behavior-clone-bias-calibration-v1.json"
FIT_SHA="b3d3664dfcf8a9818831e4dfa0f7b5f04796a59b64d73d4f5a6a11c2072b16e2"
CONTROL="embodiment-behavior-clone-wall-feedback-v1.json"
CONTROL_SHA="249fb6d19e4b8d6d96d8eb157dd3e93ae533e5a860717ced51e2767b0cae63ff"
POLICY="learned"
EPS=.001


def equivalent_wall_m(mass, length, width, height, density):
    # A = 2(w+h)t - 4t² for the hollow section. Rationalized smaller root.
    if min(length,width,height,density,mass)<=0 or not all(map(math.isfinite,(mass,length,width,height,density))):
        raise ValueError("Expected positive finite mass and dimensions")
    area=mass/(density*length)
    if area>=width*height:
        raise ValueError("Mass outside the hollow uniform tube family")
    return area/(width+height+math.sqrt((width+height)**2-4*area))


def fit_noise(doc,errors):
    a,b=doc["fit_measurements"]
    return bias.fit(a["sensitivity_nm_per_kg"],b["sensitivity_nm_per_kg"],
        a["observation_nm"]-a["background_nm"]+errors[0],b["observation_nm"]-b["background_nm"]+errors[1])


def run(sign):
    fit=fb.dynamics.load(FIT,FIT_SHA)
    control=fb.dynamics.load(CONTROL,CONTROL_SHA)
    _,_,pair,goal,_,plant,key=matched.inputs()
    knots=pair["policies"][POLICY]["knots"]
    if (key!=fit["plant_sha256"] or key!=control["variant_sha256"] or pair["task_id"]!=fit["first_task_id"]
        or fb.bc._digest(knots[0]["q_rad"])!=fit["first_pose"] or
        fb.bc._digest([pair["design_sha256"],pair["task_id"],POLICY,knots])!=control["source_trajectory_sha256"][POLICY]):
        raise ValueError("Different plant, original fit pose or frozen command")
    errors=[sign*EPS,-sign*EPS]
    estimate=fit_noise(fit,errors)
    link=plant.link("forearm")
    sec=link.genome.section
    thickness=equivalent_wall_m(estimate["mass_kg"],link.length_m,sec.outer_width_m,sec.outer_height_m,2700.)
    model=matched.wall.section_arm(plant,(sec.outer_width_m*1000,sec.outer_height_m*1000,thickness*1000))
    if not math.isclose(model.link("forearm").mass_kg(2700.),estimate["mass_kg"],abs_tol=1e-14,rel_tol=0):
        raise ValueError("Inferred mass and controller section disagree")
    clean=fit_noise(fit,[0.,0.])
    if not math.isclose(clean["mass_kg"],link.mass_kg(2700.),abs_tol=1e-12,rel_tol=0):
        raise ValueError("Clean fit does not match archived baseline")
    q=np.asarray([k["q_rad"] for k in knots])
    runs=[fb.simulate(plant,q,goal,n,integrator="explicit_midpoint",controller_arm=model) for n in (4,8)]
    return dict(fit_noise_nm=errors,estimated_mass_kg=estimate["mass_kg"],estimated_bias_nm=estimate["bias_nm"],
                controller_equivalent_wall_mm=thickness*1000,controller_sha256=fb.bc._digest(model.model_dump(mode="json")),
                mass_error_kg=estimate["mass_kg"]-link.mass_kg(2700.),runs=runs)


def study():
    control=fb.dynamics.load(CONTROL,CONTROL_SHA)
    fit=fb.dynamics.load(FIT,FIT_SHA)
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("positive_then_negative","negative_then_positive"),pool.map(run,(1,-1)),strict=True))
    results=[]
    for name,c in cases.items():
        metrics=[]
        for i,(a,b) in enumerate(zip(control["cases"][POLICY]["runs"],c["runs"],strict=True)):
            diff={k:None if a[k] is None or b[k] is None else b[k]-a[k] for k in
                  ("endpoint_goal_error_m","tracking_rms_m","requested_margin_nm","clipped_updates")}
            metrics.append(dict(plant_hz=(192,384)[i],minus_clean=diff,checks=b["checks"]))
        a,b=[r["endpoint_goal_error_m"] for r in c["runs"]]
        change=None if a is None or b is None else (b-a)*1e6
        results.append(dict(case=name,rates=metrics,endpoint_refinement_change_um=change,
                            within_2um=None if change is None else abs(change)<=2))
    return fb.bc.seal(dict(schema="daedalus.bc_calibration_replay.v1",fit_file_sha256=FIT_SHA,
        matched_file_sha256=CONTROL_SHA,split="development",policy=POLICY,checkpoint_sha256=control["checkpoint_sha256"],
        trajectory_sha256=control["source_trajectory_sha256"][POLICY],pair_id=control["source_pair_id"],
        task_id=control["task_id"],plant_sha256=control["variant_sha256"],payload_kg=0.,control_hz=fb.HZ,
        peak_reading_error_nm=EPS,clean_estimate=fit_noise(fit,[0.,0.]),clean_runs=control["cases"][POLICY]["runs"],
        cases=cases,comparisons=results,scope="Two opposite corners that attain the extreme forearm mass errors "
        "for the unloaded two-hold fit. This does not bound task error for all reading errors. For replay only, "
        "assume known uniform rectangular tube family, density, length and outer dimensions; the estimated mass "
        "uniquely sets controller wall, gravity and inertia in that family. Bias represents calibration sensor "
        "offset only and is not an applied joint torque. Physical plant stays at 3 mm."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
