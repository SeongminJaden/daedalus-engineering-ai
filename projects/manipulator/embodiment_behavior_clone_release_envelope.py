"""Torque identification at the two actual releases, conditioned on observed joint poses."""
import json

import numpy as np
from core.assembly import gravity_vector, joint_torques
from . import embodiment_behavior_clone_load_triples as triples
from . import embodiment_behavior_clone_second_extension as extension

SOURCE=("embodiment-behavior-clone-second-extension-v1.json",
        "8344dfedaedf242a3238acda907213be9e203a762f6fba7e72da7595d350fc0b")
leg=extension.preceding.leg


def study():
    fb=leg.hold.fb
    load=fb.dynamics.load
    last=load(*SOURCE)
    first=load(*leg.SOURCE)
    start=load(*leg.hold.SOURCE)
    rank=load(*leg.stop.RANK)
    inputs=load(*triples.PARENT)
    nominal_poses=load(*triples.pair.SOURCES["poses"])["poses"]
    ticks=rank["selected_ticks"]
    if ticks!=[0,36,72] or start["ranked_ticks"]!=ticks or nominal_poses["0"]["q_rad"]!=start["start_q_rad"]:
        raise ValueError("Changed planned route")
    nominal=triples.screen(inputs,nominal_poses,[ticks])[0]
    ranked=next(r for r in rank["ranking"]["cases"] if r["ticks"]==ticks)
    if abs(ranked["margin_nm"]-nominal["margin_nm"])>1e-12 or ranked["decision"]!=nominal["decision"]:
        raise ValueError("Nominal archive mismatch")
    access=leg.hold.access
    original=access.loaded.model.source.matched.inputs()[-2]
    cases={}
    for wall in (2,3):
        name=f"{wall}mm"
        releases=[report["cases"][name] for report in (first,last)]
        for r in releases:
            if (not r["release_eligible"] or r["release_state"]!=r["final_state"] or
                    any(r["release_state"][k]!=r["poses"][-1][k] for k in ("q_rad","v_rad_s"))):
                raise ValueError("Unverified release pose")
        poses={t:{"q_rad":v} for t,v in zip(ticks,[start["start_q_rad"]]+
                  [r["release_state"]["q_rad"] for r in releases],strict=True)}
        arm=access.tare.beam.section_arm(original,(50,70,wall))
        result=triples.screen(inputs,poses,[ticks])[0]
        observed=[joint_torques(arm, p["q_rad"],access.loaded.model.source.DENSITY,
                               tip_force_n=.25*gravity_vector())[1:3].tolist() for p in poses.values()]
        cases[name]=dict(**result,q_rad=[p["q_rad"] for p in poses.values()],
            synthetic_250g_offset_corrected_static_centers_nm=observed,
            release_speeds_m_s=[r["poses"][-1]["tcp_speed_m_s"] for r in releases],
            first_combined_end_ticks=[r["first_end_ticks"]["combined"] for r in releases],
            margin_change_from_nominal_nm=result["margin_nm"]-nominal["margin_nm"])
    return fb.bc.seal(dict(schema="daedalus.bc_release_envelope.v1",first_release_sha256=leg.SOURCE[1],
        second_release_sha256=SOURCE[1],start_sha256=leg.hold.SOURCE[1],nominal_ranking_sha256=leg.stop.RANK[1],
        load_bounds_sha256=triples.PARENT[1],mass_limits_kg=inputs["mass_limits_kg"],
        per_axis_center_radius_m=inputs["center_half_width_m"],channels=inputs["channels"],
        per_channel_error_nm=inputs["per_reading_error_nm"],nominal=nominal,actual=cases,
        scope="Shared initial pose and each simulated arm's two achieved release poses. Both competing walls "
              "are evaluated on the identical observed triple within each comparison. One fixed hypothetical "
              "mass and tool-frame center per wall explain all six static torques. Calibrated offsets and "
              "exact observed angles; uncertainty on those angles and velocity-dependent sensor errors are "
              "outside this screen. The physical simulation used 250 g at TCP; no measured torque samples."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
