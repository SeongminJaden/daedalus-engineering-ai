"""Discrete, directional brackets for the simulated 72-command release criterion."""
import json
from concurrent.futures import ProcessPoolExecutor
from . import embodiment_behavior_clone_detour_wall_uncertainty as prior

SOURCE = ("embodiment-behavior-clone-detour-wall-uncertainty-v1.json",
          "a669540d775352c97c1ae3063c91fc21d626f80355ef8fcf0845b6bdab1aee1b")
OFFSETS = (-.075,-.050,-.025,.025,.050,.075)


def evaluate(args):
    case,offset = args
    fit,cad = prior.fit,prior.cad
    read = fit.matrix.load
    previous = read(*prior.SOURCE)["rows"][case]
    source = read(*prior.conditioned.replay.SOURCE)
    out = fit.lut.timing.delayed.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    access = out.leg.hold.access
    digest = out.leg.hold.fb.bc._digest
    geo = next(g for g in read(*out.plant.SOURCE)["candidates"] if g["dimensions_mm"]==[70,100,1.4])
    setback = next(s["result"] for s in read(*cad.pair.budget.SETBACK)["designs"] if s.get("design_sha256")==geo["section_design_sha256"])
    wall = round(geo["cases"][case]["wall_mm"]+offset,3)
    parts = cad.components(geo["dimensions_mm"],wall,setback,geo["channel_mm"],read(*cad.pair.SOURCE)["density_kg_m3"])
    arm = access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    inputs = source["rows"][case]
    props = cad.properties(parts)
    estimate,_,grid = prior.conditioned.conditioned_fit(arm,props,source["nominal_setup"],inputs["applied_nm"],inputs["observations_rad"])
    run,metrics = fit.swap.exact.control.endpoint((case,estimate))
    prior.conditioned.replay.verify(run,previous["new_run"],dict(inputs,two_interval_kg=estimate))
    return dict(wall_error_mm=offset,assumed_wall_mm=wall,estimated_kg=estimate,outcome=metrics,
                rigid_properties_sha256=digest(props),grid_sha256=grid,replay_sha256=digest(run))


def brackets(rows,sign):
    ordered = sorted((r for r in rows if sign*r["wall_error_mm"]>=0),key=lambda r:abs(r["wall_error_mm"]))
    return [[a["wall_error_mm"],b["wall_error_mm"]] for a,b in zip(ordered,ordered[1:])
            if a["outcome"]["status"]!=b["outcome"]["status"]]


def study():
    archive = prior.fit.matrix.load(*SOURCE)
    cases = {}
    tasks = [(case,offset) for case in archive["cases"] for offset in OFFSETS]
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(evaluate,tasks))
    for case,parent in archive["cases"].items():
        rows = [{k:r[k] for k in ("wall_error_mm","assumed_wall_mm","estimated_kg","outcome","replay_sha256","rigid_properties_sha256")} for r in parent["rows"]]
        rows.extend(r for (plant,_),r in zip(tasks,results) if plant==case)
        rows.sort(key=lambda r:r["wall_error_mm"])
        cases[case] = dict(rows=rows,negative_transitions_mm=brackets(rows,-1),positive_transitions_mm=brackets(rows,1),
                           fit_inputs_sha256=parent["fit_inputs_sha256"],physical_properties_sha256=parent["physical_properties_sha256"])
    return prior.fit.matrix.seal(dict(schema="daedalus.bc_detour_wall_bracket.v1",source_sha256=SOURCE[1],cases=cases,
        scope="Adjacent tested offsets with different observed status, ordered outward from matched geometry. Unsampled offsets and monotonicity unverified. Synthetic single-trajectory brackets only."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
