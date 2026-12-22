"""One additional control period between first-interval observations and payload adoption."""
import json
import numpy as np
from . import embodiment_behavior_clone_detour_first_update as immediate

SOURCE=("embodiment-behavior-clone-detour-first-update-v1.json",
        "e7e37e592eaf8c26f7bdb7ca5e3070d4d87038eaa885eb7371539b09859b81eb")


def study():
    prior=immediate.estimator.history.prior
    matched=prior.matrix.reset.matched
    fb=matched.timing.timing.prior.outbound.plant.prior.fb
    previous=fb.dynamics.load(*SOURCE)
    fixed=fb.dynamics.load(*immediate.estimator.history.SOURCE)
    if previous["fixed_control_sha256"]!=immediate.estimator.history.SOURCE[1]:
        raise ValueError("Fixed-control source differs")
    receipt=previous["receipt"]
    def lookup(q0,v0,tau,q1):
        # Reuse the previously computed fit only when every estimator input matches.
        step=previous["observation_bin_rad"]
        quant=lambda q:(np.rint(q/step)*step).tolist()
        inputs=dict(q0_rad=quant(q0),v0_rad_s=v0.tolist(),applied_nm=tau,q1_rad=quant(q1))
        if fb.bc._digest(inputs)!=receipt["observations_sha256"]:
            raise ValueError("First-interval observations differ")
        return receipt["fit"]["estimate_kg"]
    run,kinematics,_=matched.run(zero_integral=True,controller_payload_kg=.25,first_interval_fit=lookup,fit_delay_ticks=1)
    old=fixed["run"]
    if (run["initial_state"]!=old["initial_state"] or run["command_reference_sha256"]!=old["command_reference_sha256"]
            or run["motion"]["control_tick_q_rad"][:3]!=old["motion"]["control_tick_q_rad"][:3]
            or kinematics!=previous["raw_reference_kinematics_sha256"]):
        raise ValueError("Unmatched inputs or first two states")
    for new,base in zip(run["commands"][:2],old["commands"][:2],strict=True):
        if any(new[k]!=base[k] for k in ("requested_nm","applied_nm","demanded_acceleration_rad_s2")):
            raise ValueError("Changed pre-update command")
    return fb.bc.seal(dict(schema="daedalus.bc_detour_first_delay.v1",source_sha256=SOURCE[1],
        fixed_source_sha256=previous["fixed_control_sha256"],receipt=receipt,delay_ticks=1,delay_s=1/48,
        observation_tick=1,update_before_zero_based_command=2,run=run,
        comparison=dict(**previous["comparison"],one_tick_delay=prior.matrix.metrics(run["motion"],run["hold"])),
        scope="Preserve both original 250 g commands, adopt stored fit from verified first-interval inputs before "
        "command three. One additional 48 Hz control period of latency, no observations from command two enter the fit. "
        "Fit retained through hold. Synthetic 275 g composite plant, ideal feedback, one development route."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
