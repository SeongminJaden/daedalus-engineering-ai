"""Two-interval nominal-model fit on the same pre-adoption command histories."""
import json
import numpy as np
from . import embodiment_behavior_clone_detour_wall_swap as swap

SOURCE = ("embodiment-behavior-clone-detour-wall-swap-v1.json",
          "5d94ce0fdaa2afd1db97248b4cc5ec61e2692f504e0c626da73f5436064d1395")
matrix = swap.exact.control.matrix
lut = matrix.replay.wall.adoption.lut


def project(predictions, observations):
    poses = np.asarray(predictions).reshape(len(lut.GRID_KG), 12)
    y = np.asarray(observations).reshape(12)
    delta = np.diff(poses,axis=0)
    norms = np.sum(delta**2,axis=1)
    if not np.isfinite(poses).all() or not np.isfinite(y).all() or np.any(norms <= 1e-24):
        raise ValueError("Unobservable or invalid pose grid")
    fractions = np.clip(np.sum((y-poses[:-1])*delta,axis=1)/norms,0.,1.)
    errors = np.linalg.norm(poses[:-1]+fractions[:,None]*delta-y,axis=1)
    i = int(np.argmin(errors))
    return float(lut.GRID_KG[i]+fractions[i]*(lut.GRID_KG[i+1]-lut.GRID_KG[i])),float(errors[i])


def study():
    parent = matrix.load(*SOURCE)
    controls = matrix.load(*swap.SOURCE)
    wall = matrix.load(*matrix.replay.SOURCE)
    out = lut.timing.delayed.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    fb,access = out.leg.hold.fb,out.leg.hold.access
    shape = next(g for g in matrix.load(*out.plant.SOURCE)["candidates"] if g["dimensions_mm"]==[70,100,1.4])
    setup = wall["nominal_setup"]
    if fb.bc._digest(shape["cases"]["nominal"]) != setup["rigid_properties_sha256"] or parent["exact_source_sha256"] != swap.SOURCE[1]:
        raise ValueError("Unmatched lineage")
    arm = access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],shape["dimensions_mm"])
    def predict(mass,torques):
        q,v = np.array(setup["q0_rad"]),np.array(setup["v0_rad_s"])
        def solve(arm,q,v,tau,density):
            m,g,c = out.plant.plant_terms(arm,q,v,shape["cases"]["nominal"],mass,density=density)
            return np.linalg.solve(m,tau-g-c)
        path = []
        for torque in torques:
            for _ in range(4):
                q,v = fb.midpoint_step(arm,q,v,np.array(torque),1/192,plant_acceleration=solve)
            path.append(q.tolist())
        return path
    rows = {}
    for case,run in controls["exact_runs"].items():
        commands = run["commands"][:2]
        torques = [c["applied_nm"] for c in commands]
        if [c["controller_payload_kg"] for c in commands] != [.25,.25] or torques[0]!=setup["applied_nm"]:
            raise ValueError("Nonmatching commands before adoption")
        obs = np.rint(np.array(run["motion"]["control_tick_q_rad"][1:3])/.0001)*.0001
        grid = [predict(mass,torques) for mass in lut.GRID_KG]
        first = lut.lookup(dict(setup=setup,masses_kg=lut.GRID_KG,next_positions_rad=[p[0] for p in grid]),setup,obs[0])
        if first != wall["cases"][case]["lookup"]:
            raise ValueError("Failed to reproduce original one-observation control")
        estimate,residual = project(grid,obs)
        truth = run["payload_kg"]
        rows[case] = dict(one_interval_kg=first["estimate_kg"], two_interval_kg=estimate,
                          one_error_g=1000*(first["estimate_kg"]-truth), two_error_g=1000*(estimate-truth),
                          residual_norm_rad=residual,observations_rad=obs.tolist(),applied_nm=torques,
                          grid_sha256=fb.bc._digest(grid),physical_properties_sha256=wall["cases"][case]["physical_properties_sha256"])
    return matrix.seal(dict(schema="daedalus.bc_detour_wall_two_observations.v1",source_sha256=SOURCE[1],
        exact_controls_sha256=swap.SOURCE[1],one_interval_source_sha256=matrix.replay.SOURCE[1],nominal_setup=setup,
        rows=rows,scope="Equal weight on twelve rounded joint positions. Propagate unrounded predicted state between intervals. Each second applied torque comes from its own trajectory; physical properties and 275 g truth used only for provenance and scoring. Offline fits only; no adoption timing or closed-loop results."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
