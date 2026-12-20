"""Size one nominal support for four archived profile B rigid trajectories at station 01."""
import argparse
from fractions import Fraction
import json
import math

from . import embodiment_wall_profile_assignment_phase as phase
from .embodiment_fixture_section_wall_resize import size

PHASE_SHA = "94c8535c4eb7ebac821f5653efde7e716ba73457f9b563f8276294edf75e8f91"


def assess(rows, limits, rating_cap):
    if not math.isfinite(rating_cap) or rating_cap <= 0:
        raise ValueError("Expected a positive finite nominal support cap")
    if limits["loss_fraction"] != .1:
        raise ValueError("Expected the archived 10% stiffness shortfall")
    intervals = []
    for r in rows:
        support = r["trial"]["support"]
        if not support or not r["trial"]["rigid"]["completed"] or r["trial"]["sample_count"] != 768:
            return dict(status="unassessed_incomplete_evidence", case=r["case"], eligible=False)
        intervals.append(dict(case=r["case"],lower_nm_rad=support["lower_nm_rad"],
                              verified_upper_nm_rad=support["upper_or_witness_nm_rad"],
                              upper_source="passing_nominal_witness" if support["upper_is_witness"] else "full_interval"))
    floor=limits["required_margin_nm_rad"]
    nominal,checks=size(intervals,floor)
    governing=max(intervals,key=lambda r:r["lower_nm_rad"])
    previous=math.nextafter(nominal,-math.inf)
    if Fraction(previous)*9/10 >= Fraction(governing["lower_nm_rad"])+Fraction(floor):
        raise ValueError("Previous representable nominal also passes lower bound")
    mass_pass=limits["worst_manufactured_mass_kg"]<=limits["forearm_mass_cap_kg"]
    reasons=[]
    if not mass_pass:
        reasons.append("forearm_mass")
    if nominal>rating_cap:
        reasons.append("nominal_stiffness_cap")
    cases=[]
    for row,check in zip(rows,checks,strict=True):
        trial=row["trial"]
        rigid=trial["rigid"]
        motion_pass=rigid["dwell_pass"] and rigid["clip_count"]==0 and rigid["transfer_rms_m"]<=limits["tracking_cap_m"]
        within=check["lower_pass"] and check["upper_status"]=="verified"
        if not within:
            reasons.append(check["upper_status"] if check["upper_status"]!="verified" else "lower_reserve")
        if not motion_pass:
            reasons.append("rigid_motion")
        cases.append(dict(**check,rigid=rigid,rigid_pass=motion_pass,
                          original_nominal_displacement_m=trial["common_support_peaks"]["displacement_m"]["displacement_m"],
                          original_effective_margin_nm_rad=trial["support"]["effective_margin_nm_rad"],
                          resized_displacement_certified_by_interval=within,
                          resized_reserve_surplus_nm_rad=check["effective_margin_nm_rad"]-floor))
    return dict(status="assessed",eligible=not reasons,reasons=sorted(set(reasons)),cases=cases,
                governing_case=governing["case"],minimum_nominal_nm_rad=nominal,nominal_cap_nm_rad=rating_cap,
                nominal_cap_headroom_nm_rad=rating_cap-nominal,effective_at_maximum_loss_nm_rad=nominal*.9,
                preceding_nominal_nm_rad=previous,preceding_fails_governing_reserve=True, mass_pass=mass_pass,
                worst_manufactured_mass_kg=limits["worst_manufactured_mass_kg"])


def study(rating_cap=2030000.):
    ref=phase.bias.prior.ref
    archived=ref.frozen("embodiment-wall-profile-assignment-phase-v1.json",PHASE_SHA)
    sources=archived["source_sha256"]
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",sources["limits"])
    if (archived["task_sha256"]!=control["task_sha256"] or archived["split"]!="development" or
        archived["displacement_limit_m"]!=control["displacement_limit_m"] or archived["profile"]!="B"):
        raise ValueError("Incompatible archived structural limits")
    rows=[]
    for c in archived["cases"]:
        name=c["assignment"]
        stem="screen" if name=="matched" else "torque"
        zero=ref.frozen(f"embodiment-wall-profile-{stem}-v1.json",sources[name])
        base,=(r["trial"] for r in zero["cases"] if r.get("profile",r)["fractions"]==archived["fractions"])
        for origin,trial in ((0.,base),(.5,c["half_trial"])):
            rows.append(dict(case=dict(assignment=name,velocity_phase=origin),trial=trial))
    limits={**control,"tracking_cap_m":archived["tracking_cap_m"]}
    return dict(schema="daedalus.wall_profile_support.v1",split=archived["split"],task_id=archived["task_id"],
                task_sha256=archived["task_sha256"],profile="B",fractions=archived["fractions"],physical_wall_mm=5.94,
                source_sha256={"phase":PHASE_SHA,**sources},loss_fraction=limits["loss_fraction"],
                original_nominal_nm_rad=archived["nominal_nm_rad"],required_margin_nm_rad=limits["required_margin_nm_rad"],
                displacement_limit_m=limits["displacement_limit_m"],tracking_cap_m=limits["tracking_cap_m"],
                mass_cap_kg=limits["forearm_mass_cap_kg"],result=assess(rows,limits,rating_cap),
                scope="Four sampled station 01 trajectories. Resized displacement is bounded by the archived allowable stiffness "
                      "interval. Numerical peaks refer only to the original rating. Rigid motion is independent of support stiffness "
                      "in the one-way model. Mass cap applies to the forearm. Support hardware and its mass were not modeled.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rating-cap-nm-rad",type=float,default=2030000.)
    print(json.dumps(study(parser.parse_args().rating_cap_nm_rad),indent=2,sort_keys=True,allow_nan=False))
