"""Paired ±0.1 mm estimator wall errors at fixed physical endpoints."""
import json
from concurrent.futures import ProcessPoolExecutor
from . import embodiment_behavior_clone_detour_composite as cad
from . import embodiment_behavior_clone_detour_wall_conditioned as conditioned

SOURCE = ("embodiment-behavior-clone-detour-wall-conditioned-v1.json",
          "c3366ab6f31d116da79f2910035b4e626ead4dcb2cb78f4e114528f7885940f6")
fit = conditioned.fit


def evaluate(case):
    read = fit.matrix.load
    matched = read(*SOURCE)["rows"][case]
    previous = read(*conditioned.SOURCE)
    source = read(*conditioned.replay.SOURCE)
    out = fit.lut.timing.delayed.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    access = out.leg.hold.access
    digest = out.leg.hold.fb.bc._digest
    model = read(*out.plant.SOURCE)
    budget = read(*cad.pair.SOURCE)
    setbacks = read(*cad.pair.budget.SETBACK)
    geo = next(g for g in model["candidates"] if g["dimensions_mm"]==[70,100,1.4])
    setback = next(s["result"] for s in setbacks["designs"] if s.get("design_sha256")==geo["section_design_sha256"])
    def properties(t):
        parts = cad.components(geo["dimensions_mm"],t,setback,geo["channel_mm"],budget["density_kg_m3"])
        return cad.properties(parts)
    actual = geo["cases"][case]
    for prop in (actual,geo["cases"]["nominal"]):
        if any(prop[k]!=v for k,v in properties(prop["wall_mm"]).items()):
            raise ValueError("CAD reconstruction failed")
    arm = access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    inputs = source["rows"][case]
    base = matched["new_run"]
    rows = []
    for error in (-.1,0.,.1):
        t = round(actual["wall_mm"]+error,1)
        props = properties(t)
        if error == 0:
            estimate,run,metrics = matched["conditioned_kg"],base,matched["outcome"]
        elif t == 1.4:
            estimate,run,metrics = inputs["two_interval_kg"],previous["two_interval_runs"][case],previous["outcomes"][case]["two"]
        else:
            estimate,_,_ = conditioned.conditioned_fit(arm,props,source["nominal_setup"],inputs["applied_nm"],inputs["observations_rad"])
            run,metrics = fit.swap.exact.control.endpoint((case,estimate))
        conditioned.replay.verify(run,base,dict(inputs,two_interval_kg=estimate))
        rows.append(dict(assumed_wall_mm=t,wall_error_mm=error,estimator_rigid_properties=props,
                         rigid_properties_sha256=digest(props),estimated_kg=estimate,error_g=(estimate-run["payload_kg"])*1000,
                         outcome=metrics,replay_sha256=digest(run),new_run=run if t in (1.2,1.6) else None,
                         common_tick24=run["hold"]["poses"][24]["position_error_m"]))
    return dict(physical_wall_mm=actual["wall_mm"],physical_properties_sha256=digest(actual),
                fit_inputs_sha256=digest([inputs["applied_nm"],inputs["observations_rad"]]),rows=rows)


def study():
    cases = ("thin","thick")
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = dict(zip(cases,pool.map(evaluate,cases)))
    return fit.matrix.seal(dict(schema="daedalus.bc_detour_wall_uncertainty.v1",source_sha256=SOURCE[1],
        nominal_replay_sha256=conditioned.SOURCE[1], fit_source_sha256=conditioned.replay.SOURCE[1],
        setback_sha256=cad.pair.budget.SETBACK[1],budget_sha256=cad.pair.SOURCE[1],cases=rows,
        scope="Only assumed estimator wall changes. 1.2 and 1.6 mm are hypothetical properties reconstructed from the same gross-solid CAD model. No additional physical plants, measured walls, continuous tolerance guarantees or real-time qualification."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
