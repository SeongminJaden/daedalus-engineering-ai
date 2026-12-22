"""Nominal composite and original with known 275 g from outbound start through hold."""
import json
from . import embodiment_behavior_clone_detour_composite_known_hold as timing

SOURCE = ("embodiment-behavior-clone-detour-composite-known-hold-v1.json",
          "e4bf665b816dc18256377841339b9ddc75228fc5c54a3a27cd0f3d2f25302266")


def study():
    hold=timing.prior
    outbound=hold.outbound
    fb=outbound.leg.hold.fb
    read=fb.dynamics.load
    earlier=read(*SOURCE)
    old=read(*hold.SOURCE)
    archive=read(*timing.historical.ORACLE)["cases"]["2mm"]["275"]
    if earlier["outbound_sha256"]!=hold.SOURCE[1] or earlier["known_at_start_sha256"]!=timing.historical.ORACLE[1]:
        raise ValueError("Timing comparison lineage differs")
    motion=outbound.paired_motion(timing.historical.ORACLE,.275)
    for k in ("initial_state","frozen_integral_rad_s2","command_reference_sha256","controller_sha256",
              "nominal_rigid_properties_sha256","physical_payload_kg"):
        if motion[k]!=old[k]:
            raise ValueError("Prior paired control differs: "+k)
    geometry=next(g for g in read(*outbound.plant.SOURCE)["candidates"] if g["dimensions_mm"]==[70,100,1.4])
    result=hold.composite_hold(motion,geometry,read(*outbound.leg.extension.SOURCE))
    oracle=archive["hold"]
    if timing.summary(oracle)!=earlier["original_known_at_start"] or oracle["first_end_ticks"]["combined"]!=62:
        raise ValueError("Historical original hold differs")
    if result["status"]!="unreached" and any(result["initial_state"][k]!=motion["cases"]["composite"]["actual_final"][k]
                                              for k in ("q_rad","v_rad_s")):
        raise ValueError("Composite hold state reset")
    return fb.bc.seal(dict(schema="daedalus.bc_detour_composite_known_start.v1",source_sha256=SOURCE[1],
        known_original_sha256=timing.historical.ORACLE[1],outbound=motion,composite_hold=result,
        comparison=dict(original_from_start=timing.summary(oracle),composite_at_hold=earlier["cases"]["composite"]["corrected"],
                        composite_from_start=timing.summary(result) if result["status"]!="unreached" else dict(status="unreached")),
        scope="Known 275 g compensation active from command zero and retained through first hold, 2.5 mm stock controller "
        "geometry on both plants. Original outbound replay verified exactly and its linked tick-62 hold inherited after prior "
        "independent replay; composite hold starts at its own nonzero arrival velocity. No estimator, extended deadline, "
        "composite stress replay or physical qualification."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
