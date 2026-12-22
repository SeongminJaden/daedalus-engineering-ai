"""Isolate forearm rigid properties in a two-observation fit and feedback replay."""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from . import embodiment_behavior_clone_detour_wall_two_replay as replay

SOURCE = ("embodiment-behavior-clone-detour-wall-two-replay-v1.json",
          "0c55af99c14354723d25abb9840b24ed247b346291757ec92c7956f510bc6828")
fit = replay.fit


def conditioned_fit(arm, props, setup, applied_nm, observations):
    out = fit.lut.timing.delayed.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    grid = []
    for mass in fit.lut.GRID_KG:
        def acceleration(arm,q,v,tau,density):
            m,g,c = out.plant.plant_terms(arm,q,v,props,mass,density=density)
            return np.linalg.solve(m,tau-g-c)
        q,v = np.array(setup["q0_rad"]),np.array(setup["v0_rad_s"])
        poses = []
        for tau in applied_nm:
            for _ in range(4):
                q,v = out.leg.hold.fb.midpoint_step(arm,q,v,np.asarray(tau),1/192,plant_acceleration=acceleration)
            poses.append(q.tolist())
        grid.append(poses)
    estimate,residual = fit.project(grid,observations)
    return estimate,residual,out.leg.hold.fb.bc._digest(grid)


def evaluate(case):
    baseline = fit.matrix.load(*SOURCE)
    prior = fit.matrix.load(*replay.SOURCE)
    if baseline["source_sha256"] != replay.SOURCE[1]:
        raise ValueError("Fit lineage changed")
    row = prior["rows"][case]
    out = fit.lut.timing.delayed.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    access = out.leg.hold.access
    digest = out.leg.hold.fb.bc._digest
    geo = next(g for g in fit.matrix.load(*out.plant.SOURCE)["candidates"] if g["dimensions_mm"]==[70,100,1.4])
    props = geo["cases"][case]
    if digest(props) != row["physical_properties_sha256"]:
        raise ValueError("Mismatched section")
    arm = access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    measured = [row["applied_nm"], row["observations_rad"]]
    estimate,residual,grid_hash = conditioned_fit(arm,props,prior["nominal_setup"],*measured)
    previous = baseline["two_interval_runs"][case]
    if case == "nominal":
        if estimate != row["two_interval_kg"] or grid_hash != row["grid_sha256"]:
            raise ValueError("Nominal estimator changed")
        run,metrics = previous,baseline["outcomes"][case]["two"]
    else:
        run,metrics = fit.swap.exact.control.endpoint((case,estimate))
    replay.verify(run,previous,dict(row,two_interval_kg=estimate))
    return dict(conditioned_kg=estimate,nominal_model_kg=row["two_interval_kg"],error_g=1000*(estimate-run["payload_kg"]),
                grid_sha256=grid_hash,observations_and_commands_sha256=digest(measured),section_properties_sha256=digest(props),
                residual_norm_rad=residual,outcome=metrics,previous_outcome=baseline["outcomes"][case]["two"],
                common_hold_ticks=fit.matrix.common_samples({"conditioned":run,"prior":previous}),
                new_run=run if case!="nominal" else None)


def study():
    cases = ("thin","thick","nominal")
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = dict(zip(cases,pool.map(evaluate,cases)))
    return fit.matrix.seal(dict(schema="daedalus.bc_detour_wall_conditioned.v1",source_sha256=SOURCE[1],
        fit_archive_sha256=replay.SOURCE[1],rows=rows,scope="Simulated diagnostic with correct section properties supplied. Controller geometry stays nominal. Ground truth payload enters plant and post-fit scoring only. Command-three adoption assumes zero processing delay."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
