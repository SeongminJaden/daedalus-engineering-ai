"""Apply the 0.1 mrad one-interval payload fit immediately before outbound command two."""
import json
import numpy as np
from . import embodiment_behavior_clone_detour_first_fit as estimator

SOURCE=("embodiment-behavior-clone-detour-first-fit-v1.json",
        "49dbfdf0213d9232e09cf2ec029f8bf4dc471e29a98b132a1dd183882f4ce1a0")


def study():
    prior=estimator.history.prior
    matched=prior.matrix.reset.matched
    out=matched.timing.timing.prior.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    archive=fb.dynamics.load(*SOURCE)
    fixed=fb.dynamics.load(*estimator.history.SOURCE)
    if archive["outbound_source_sha256"]!=estimator.history.SOURCE[1]:
        raise ValueError("Input provenance mismatch")
    (row,)=[r for r in archive["rows"] if r["bin_rad"]==.0001]
    geo=next(g for g in fb.dynamics.load(*out.plant.SOURCE)["candidates"]
             if g["section_design_sha256"]==fixed["run"]["section_sha256"])
    prop=geo["cases"]["nominal"]
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    receipt={}
    def update(q0,v0,applied,q1):
        if receipt:
            raise ValueError("Unexpected second fit")
        step=row["bin_rad"]
        initial=np.rint(q0/step)*step
        observed=np.rint(q1/step)*step
        inputs=dict(q0_rad=initial.tolist(),v0_rad_s=v0.tolist(),applied_nm=applied,q1_rad=observed.tolist())
        digest=fb.bc._digest(inputs)
        if digest!=row["observations_sha256"]:
            raise ValueError("Causal first-command prefix differs")
        fit=estimator.fit(lambda m:estimator.predict_pose(arm,prop,initial,v0,np.array(applied),m),observed)
        if fit!=row["fit"] or fit["estimate_kg"] is None:
            raise ValueError("First-interval fit not reproduced")
        receipt.update(observations_sha256=digest,fit=fit)
        return fit["estimate_kg"]
    run,kinematics,_=matched.run(zero_integral=True,controller_payload_kg=.25,first_interval_fit=update)
    original=fixed["run"]
    commands=run["commands"]
    if (run["initial_state"]!=original["initial_state"] or run["command_reference_sha256"]!=original["command_reference_sha256"]
            or commands[0]["applied_nm"]!=original["commands"][0]["applied_nm"]
            or run["motion"]["control_tick_q_rad"][:2]!=original["motion"]["control_tick_q_rad"][:2]
            or commands[1]["update_state"]["q_rad"]!=original["motion"]["control_tick_q_rad"][1]):
        raise ValueError("First state or applied command changed")
    return fb.bc.seal(dict(schema="daedalus.bc_detour_first_update.v1",source_sha256=SOURCE[1],
        fixed_control_sha256=estimator.history.SOURCE[1],initial_controller_payload_kg=.25,
        hold_controller_payload_kg=receipt["fit"]["estimate_kg"],observation_bin_rad=.0001,
        update_before_zero_based_command=1,raw_reference_kinematics_sha256=kinematics,receipt=receipt,run=run,
        comparison=dict(**fixed["comparison"],early_estimate=prior.matrix.metrics(run["motion"],run["hold"])),
        scope="Zero assumed acquisition and processing latency: command one at 250 g, sample q1 and fit at its "
        "end; use fit immediately for command two and all subsequent commands including hold. Quantize only estimator "
        "position inputs; feedback and simulated states remain unrounded. Initial velocity and applied torque exact. "
        "Simulated 275 g load enters physical dynamics and residual scoring only; one development route."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
