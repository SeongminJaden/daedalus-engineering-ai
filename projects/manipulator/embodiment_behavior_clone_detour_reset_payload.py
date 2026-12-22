"""Test a 25 g controller payload underestimate after the successful matched reset."""
import json
from . import embodiment_behavior_clone_detour_integral_matrix as matrix

SOURCE=("embodiment-behavior-clone-detour-integral-matrix-v1.json",
        "834fff7aaaf7f7e5c090b54f8562e5566a588fa2179e065fb3d5f96db3ba3432")


def study():
    fb=matrix.reset.matched.timing.timing.prior.outbound.plant.prior.fb
    source=fb.dynamics.load(*SOURCE)
    control=fb.dynamics.load(*matrix.SOURCE)["run"]
    if source["source_sha256"]!=matrix.SOURCE[1] or matrix.metrics(control["motion"],control["hold"])!=source["matrix"]["matched_zero"]:
        raise ValueError("Successful control lineage differs")
    run,kinematics,_=matrix.reset.matched.run(zero_integral=True,controller_payload_kg=.25)
    if kinematics!=source["raw_reference_kinematics_sha256"] or control["hold"]["first_end_ticks"]["combined"]!=12:
        raise ValueError("Changed reference or successful control")
    for k in ("initial_state","section_sha256","rigid_properties_sha256","frozen_integral_rad_s2",
              "command_reference_sha256","controller_hz","plant_hz","payload_kg"):
        if run[k]!=control[k]:
            raise ValueError("Unmatched trial: "+k)
    if run["commands"][0]["demanded_acceleration_rad_s2"]!=control["commands"][0]["demanded_acceleration_rad_s2"]:
        raise ValueError("The first feedback demand changed")
    return fb.bc.seal(dict(schema="daedalus.bc_detour_reset_payload.v1",source_sha256=SOURCE[1],
        control_source_sha256=matrix.SOURCE[1],physical_payload_kg=.275,controller_payload_kg=.25,
        raw_reference_kinematics_sha256=kinematics,run=run,
        comparison=dict(known=source["matrix"]["matched_zero"],underestimate=matrix.metrics(run["motion"],run["hold"])),
        scope="Same composite geometry, exact initial position and velocity, shared reset integral, known reference "
        "and gains. Only inverse-dynamics payload mass changes from 275 to 250 g throughout motion and hold. "
        "Static residual scoring retains physical model gravity. One simulated detour, no online estimate or hardware."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
