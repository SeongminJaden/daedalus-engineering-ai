from fractions import Fraction
import json
import math

import pytest

from projects.manipulator import embodiment_wall_profile_support as s


def test_archive_reproducible_and_governing_boundary_exact():
    archive=json.loads((s.phase.bias.prior.ref.ROOT/"embodiment-wall-profile-support-v1.json").read_bytes())
    assert s.study()==archive
    result=archive["result"]
    assert not result["eligible"] and result["reasons"]==["nominal_stiffness_cap"]
    assert len(result["cases"])==4 and result["governing_case"]==dict(assignment="torque_only",velocity_phase=.5)
    needed=max(Fraction(c["lower_nm_rad"]) for c in result["cases"])+36500
    nominal=result["minimum_nominal_nm_rad"]
    assert Fraction(math.nextafter(nominal,-math.inf))*9/10 < needed <= Fraction(nominal)*9/10
    assert s.study(nominal)["result"]["eligible"] and not s.study(math.nextafter(nominal,-math.inf))["result"]["eligible"]


def test_upper_limit_mass_tracking_and_missing_evidence():
    ref=s.phase.bias.prior.ref
    archived=ref.frozen("embodiment-wall-profile-assignment-phase-v1.json",s.PHASE_SHA)
    trial=archived["cases"][0]["half_trial"]
    limits=dict(loss_fraction=.1,required_margin_nm_rad=36500,tracking_cap_m=0.,
                worst_manufactured_mass_kg=.80,forearm_mass_cap_kg=.79)
    rows=[dict(case=dict(assignment="matched",velocity_phase=.5),trial=trial)]
    trial["support"].update(upper_or_witness_nm_rad=2000000)
    for witness,reason in ((False,"infeasible_upper_bound"),(True,"unassessed_above_upper_witness")):
        trial["support"]["upper_is_witness"]=witness
        result=s.assess(rows,limits,3000000)
        assert not result["eligible"] and set(result["reasons"])=={reason,"forearm_mass","rigid_motion"}
    trial["support"]=None
    assert s.assess(rows,limits,3000000)["status"]=="unassessed_incomplete_evidence"
    with pytest.raises(ValueError):
        s.assess(rows,limits,float("nan"))
