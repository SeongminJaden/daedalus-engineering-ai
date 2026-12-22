"""Diagnostic payload correction at the first hold, after fixed-compensation motion."""
import json
import numpy as np
from . import embodiment_behavior_clone_detour_composite_hold as prior
from . import embodiment_behavior_clone_detour_delayed_mass as historical

SOURCE = ("embodiment-behavior-clone-detour-composite-hold-v1.json",
          "fadff12059070ba8b80494582fd781946d5b6d0e066d6beb8da14ece96ca462e")


def summary(row):
    last=row["poses"][-1]
    return dict(status=row["status"],end_ticks=row["first_end_ticks"],updates=len(row["commands"]),
                final_position_error_m=last["position_error_m"],final_speed_m_s=last["tcp_speed_m_s"],
                final_orientation_error_rad=last["rotation_error_rad"],torque_headroom_nm=row["torque_headroom_nm"],
                clips=row["clipped_updates"],integral_cap_updates=row["integral_cap_updates"],
                sampled_clearance=row["clearance"]["observed_sampled_pass"])


def study():
    fb=prior.outbound.plant.prior.fb
    read=fb.dynamics.load
    baseline=read(*SOURCE)
    outbound=read(*prior.SOURCE)
    original=read(*prior.outbound.CONTROL)["cases"]["2mm"]["275"]
    known_archive=read(*historical.ORACLE)
    known=known_archive["cases"]["2mm"]["275"]
    if (baseline["source_sha256"]!=prior.SOURCE[1] or baseline["control_sha256"]!=prior.outbound.CONTROL[1] or
            known_archive["source_sha256"]!=prior.outbound.CONTROL[1] or outbound["controller_payload_kg"]!=.25 or
            outbound["physical_payload_kg"]!=.275 or original["motion"]["arrival"]!=outbound["cases"]["original"]["actual_final"]):
        raise ValueError("Changed physical setup, entry or archive")
    def run_original(motion):
        return prior.archive.run(2,damping=13.2,arrival=motion,plant_payload_kg=.275,controller_payload_kg=.275)
    oracle=run_original(known["motion"])
    if oracle!=known["hold"] or known["motion"]["initial_state"]!=original["motion"]["initial_state"]:
        raise ValueError("Historical known-at-start control does not reproduce")
    original_hold=run_original(original["motion"])
    geometry=next(g for g in read(*prior.outbound.plant.SOURCE)["candidates"] if g["dimensions_mm"]==[70,100,1.4])
    composite_hold=prior.composite_hold(dict(outbound,controller_payload_kg=.275),geometry,
                                       read(*prior.outbound.leg.extension.SOURCE))
    trials={}
    for name,row in (("original",original_hold),("composite",composite_hold)):
        old=baseline["cases"][name]
        if any(row[k]!=old[k] for k in ("initial_state","carried_integral_rad_s2")) or row["poses"][0]!=old["poses"][0]:
            raise ValueError("Payload intervention changed pre-hold state")
        trials[name]=dict(fixed_comparison=summary(old),corrected=summary(row),hold=row,
                          outbound_observation_sha256=fb.bc._digest(outbound["cases"][name]),
                          first_command_change_nm=np.subtract(row["commands"][0]["requested_nm"],
                                                            old["commands"][0]["requested_nm"]).tolist())
    return fb.bc.seal(dict(schema="daedalus.bc_detour_composite_known_hold.v1",source_sha256=SOURCE[1],
        outbound_sha256=prior.SOURCE[1],known_at_start_sha256=historical.ORACLE[1],controller_outbound_kg=.25,
        controller_hold_kg=.275,physical_payload_kg=.275,cases=trials,original_known_at_start=summary(oracle),
        known_at_start_same_hold_arrival=oracle["initial_state"]==original_hold["initial_state"],
        scope="Known physical payload supplied only before first hold command. Same mismatched midpoint-wall controller "
        "and exact paired arrivals, carried integrals and limits. Archived known-from-outbound-start original-arm "
        "hold independently replayed at its own arrival. No corresponding prior composite oracle. These are modeled "
        "residuals against actual-plant gravity with ideal knowledge; no mass estimator, hardware or extended deadline."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
