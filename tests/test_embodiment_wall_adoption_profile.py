import json
import pytest
from projects.manipulator import embodiment_wall_adoption_profile as s
from projects.manipulator.embodiment_fixture_section_tracking import ramp_mass,trial


def test_control_and_fitted_fraction_schedule():
    prior,target=.5,.5489014217905623
    for weights in s.PROFILES:
        assert [ramp_mass(prior,target,k,4,weights) for k in range(1,5)]==[
            prior+(target-prior)/3,prior+(target-prior)*2/3,prior+(target-prior)*weights[2],target]
    assert ramp_mass(prior,target,2,3)==prior+(target-prior)*2/3
    for bad in [(0.,.7,1.),(.3,.3,1.),(.2,.9,.99),(1.,)]:
        with pytest.raises(ValueError,match="cumulative"):
            trial((80,100,5.94),early_ramp_updates=3,adoption_fractions=bad)


def test_archived_profiles_combine_all_existing_caps():
    d=json.loads((s.ref.ROOT/"embodiment-wall-adoption-profile-v1.json").read_bytes())
    control=s.ref.frozen("embodiment-wall-lower-endpoint-v1.json",s.CONTROL_SHA)
    assert d["tracking_cap_m"]==.00842 and d["nominal_nm_rad"]==2030000 and d["mass_cap_kg"]==.79
    assert not any(r["verdict"]["all_pass"] for r in d["archived_controls"])
    for r,weights in zip(d["cases"],s.PROFILES,strict=True):
        run=r["trial"]
        assert r["fractions"]==list(weights) and r["matched_prefix_and_fit_verified"]
        assert run["run"]["fit"]==control["cases"][0]["run"]["fit"]
        assert r["verdict"]==s.verdict(run,control)
        assert run["sample_count"]==768
        assert r["verdict"]["all_pass"]==(
            run["rigid"]["transfer_rms_m"]<=.00842 and run["support"]["effective_margin_nm_rad"]>=36500
            and run["common_support_peaks"]["displacement_m"]["displacement_m"]<=1e-6
            and not run["rigid"]["clip_count"] and run["rigid"]["dwell_pass"])
