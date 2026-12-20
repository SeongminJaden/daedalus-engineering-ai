"""Endpoint manufacturing wall perturbations on the development station 01 ramp."""
from concurrent.futures import ProcessPoolExecutor
import json
from .embodiment_fixture_section_ramp_stress import matched_point, SUPPORT, RAMP_SHA, ref, run_case

STRESS_SHA="b2fc2ec8a161c37c3ae0933d3a42f9c28a6b47152f2059aa22f1906c90d08175"
NOMINAL=(80,100,6)


def measure(wall, *, matched_controller=False, controller_wall_mm=None, velocity_phase=.5, support=SUPPORT, task_id=None, adoption_updates=4, adoption_fractions=None, estimator_matches_physical=False, torque_matches_physical=False, predictor_matches_physical=False, command_input=None, observe=None):
    dims=(*NOMINAL[:2],wall)
    peaks={}
    def capture(state,link,moment,static,coef):
        if link.genome.section.wall_thickness_m!=wall/1000:
            raise ValueError("Unexpected structural section")
        if observe is not None:
            observe(state,link,moment,static,coef)
        row=matched_point(state,link,moment,static,coef,support=support)
        for key in ("bending_pa","displacement_m"):
            if key not in peaks or abs(row[key])>abs(peaks[key][key]):
                peaks[key]=row
    if controller_wall_mm is not None and matched_controller:
        raise ValueError("Conflicting controller wall specifications")
    controller_dims = dims if matched_controller else NOMINAL
    if controller_wall_mm is not None:
        controller_dims = (*NOMINAL[:2],controller_wall_mm)
    task_args={} if task_id is None else {"task_id":task_id}
    if command_input is not None:
        task_args["command_input"] = command_input
    if predictor_matches_physical:
        task_args["predictor_matches_physical"]=True
    if torque_matches_physical:
        task_args["torque_matches_physical"]=True
    if estimator_matches_physical:
        task_args["estimator_matches_physical"]=True
    if adoption_fractions is not None:
        task_args["adoption_fractions"]=adoption_fractions
    outcome=run_case(adoption_updates,dims=dims,controller_dims=controller_dims,observe=capture,velocity_phase=velocity_phase,**task_args)
    return dict(plant_section_mm=dims,peaks=peaks,outcome=outcome)


def study():
    nominal=ref.frozen("embodiment-fixture-section-ramp-v1.json",RAMP_SHA)["ramp"]
    stress=ref.frozen("embodiment-fixture-section-ramp-stress-v1.json",STRESS_SHA)
    reference,=(r for r in stress["cases"] if r["schedule"]=="ramp")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(measure,(5.9,6.1,6.)))
    cases.sort(key=lambda r:r["plant_section_mm"][2])
    if cases[1]["outcome"]!=nominal or json.loads(json.dumps(cases[1]["peaks"]))!=reference["peaks"]:
        raise ValueError("Nominal rigid or structural replay differs from frozen result")
    return dict(schema="daedalus.fixture_section_ramp_wall.v1",source_sha256=[RAMP_SHA,STRESS_SHA],
                task_id="panel_rows-01",velocity_phase=.5,controller_section_mm=NOMINAL,
                support_nm_rad=SUPPORT,budget_m=1e-6,verified_nominal=True,cases=cases,
                scope="Fixed nominal predictor, torque and estimator geometry; plant inertia, distributed "
                      "beam loads and stiffness follow the actual wall. Three discrete walls, 192 Hz samples, "
                      "one-way structural response. No strength, full-tolerance, or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
