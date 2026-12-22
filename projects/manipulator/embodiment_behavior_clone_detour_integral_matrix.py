"""Four development outcomes for controller model and integral history on one composite plant."""
import json
from . import embodiment_behavior_clone_detour_integral_reset as reset

SOURCE=("embodiment-behavior-clone-detour-integral-reset-v1.json",
        "0545e786c95050404d0186afb09a4671ce8aaf787d73b65ed23a7b674020ed61")


def metrics(motion,hold):
    at12=next((p for p in hold["poses"] if p["tick"]==12),None)
    return dict(outbound_rms_m=motion["tracking_rms_m"],arrival_error_m=motion["trace"][-1]["position_norm_m"],
                common_tick12_error_m=at12["position_error_m"] if at12 else None,
                common_tick12_speed_m_s=at12["tcp_speed_m_s"] if at12 else None,
                stopping_tick=hold["poses"][-1]["tick"],final_error_m=hold["poses"][-1]["position_error_m"],
                final_speed_m_s=hold["poses"][-1]["tcp_speed_m_s"],status=hold["status"],first_end_ticks=hold["first_end_ticks"],
                hold_torque_headroom_nm=hold["torque_headroom_nm"],hold_clips=hold["clipped_updates"],
                outbound_clips=motion["clipped_updates"],integral_cap_updates=hold["integral_cap_updates"],
                sampled_clearance=hold["clearance"]["observed_sampled_pass"])


def study():
    fb=reset.matched.timing.timing.prior.outbound.plant.prior.fb
    read=fb.dynamics.load
    cleared=read(*SOURCE)
    inherited=read(*reset.SOURCE)
    stock=read(*reset.matched.SOURCE)
    if cleared["source_sha256"]!=reset.SOURCE[1] or inherited["source_sha256"]!=reset.matched.SOURCE[1]:
        raise ValueError("History provenance mismatch")
    new,kinematics,_=reset.matched.run(zero_integral=True,composite_controller=False)
    match=cleared["run"]
    for key in ("section_sha256","rigid_properties_sha256","initial_state","frozen_integral_rad_s2",
                "payload_kg","command_reference_sha256","controller_hz","plant_hz"):
        if new[key]!=match[key]:
            raise ValueError("Unmatched reset comparison: "+key)
    if kinematics!=cleared["raw_reference_kinematics_sha256"]:
        raise ValueError("Reference kinematics mismatch")
    matrix=dict(stock_inherited=metrics(stock["outbound"]["cases"]["composite"]["motion"],stock["composite_hold"]),
                stock_zero=metrics(new["motion"],new["hold"]),
                matched_inherited=metrics(inherited["motion"],inherited["hold"]),
                matched_zero=metrics(match["motion"],match["hold"]))
    effects={}
    for metric in ("outbound_rms_m","common_tick12_error_m","common_tick12_speed_m_s"):
        a=matrix["stock_zero"][metric]-matrix["stock_inherited"][metric]
        b=matrix["matched_zero"][metric]-matrix["matched_inherited"][metric]
        effects[metric]=dict(stock_zero_minus_inherited=a,matched_zero_minus_inherited=b,
                             matched_minus_stock_reset_effect=b-a)
    return fb.bc.seal(dict(schema="daedalus.bc_detour_integral_matrix.v1",source_sha256=SOURCE[1],
        other_sources_sha256=[reset.SOURCE[1],reset.matched.SOURCE[1]],stock_controller_sha256=stock["outbound"]["controller_sha256"],
        raw_reference_kinematics_sha256=kinematics,new_stock_zero_run=new,matrix=matrix,effects=effects,
        scope="Known 275 g payload on the same composite rigid plant. Three archived cells plus one stock 2.5 mm "
        "controller replay with its inherited integral cleared at departure. No second reset. Interaction compares "
        "the same outbound clock and the twelfth hold tick; stopping ticks can differ. Single development detour."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
