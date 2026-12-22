"""Isolate integral history on the matched composite arm over outbound and first hold."""
import json
from . import embodiment_behavior_clone_detour_matched_geometry as matched

SOURCE=("embodiment-behavior-clone-detour-matched-geometry-v1.json",
        "1ff91c765b49173105305f4c72d88429422fcf2e30b525d9e1baa19bbb87d0fc")


def study():
    fb=matched.timing.timing.prior.outbound.plant.prior.fb
    baseline=fb.dynamics.load(*SOURCE)
    run,kinematics,_=matched.run(zero_integral=True)
    for k in ("section_sha256","rigid_properties_sha256","initial_state","payload_kg","plant_hz","controller_hz"):
        if run[k]!=baseline[k]:
            raise ValueError("Changed matched control: "+k)
    if not any(baseline["frozen_integral_rad_s2"]) or any(run["frozen_integral_rad_s2"]):
        raise ValueError("Expected one nontrivial outbound integral reset")
    def summary(record):
        h=record["hold"]
        return dict(outbound_rms_m=record["motion"]["tracking_rms_m"],arrival_error_m=record["arrival"]["position_error_m"],
                    hold_status=h["status"],first_end_ticks=h["first_end_ticks"],updates=len(h["commands"]),
                    final_position_error_m=h["poses"][-1]["position_error_m"],final_speed_m_s=h["poses"][-1]["tcp_speed_m_s"],
                    torque_headroom_nm=h["torque_headroom_nm"],clipped_hold_updates=h["clipped_updates"])
    return fb.bc.seal(dict(schema="daedalus.bc_detour_integral_reset.v1",source_sha256=SOURCE[1],
        raw_reference_kinematics_sha256=kinematics,inherited_integral_rad_s2=baseline["frozen_integral_rad_s2"],
        baseline_command_reference_sha256=baseline["command_reference_sha256"],
        run=run,comparison=dict(inherited=summary(baseline),zero=summary(run)),
        scope="Zero the integral once before motion and freeze it over 25 commands. The stationary hold takes "
        "that value and immediately resumes the same integrator on its actual arrival. The original command-reference "
        "digest includes integral bias; the raw kinematic reference is common. Known 275 g payload, matched "
        "composite inverse dynamics, 72-command hold budget. No physical transfer or other initial states tested."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
