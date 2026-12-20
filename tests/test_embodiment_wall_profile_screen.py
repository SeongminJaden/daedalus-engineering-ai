import json
from projects.manipulator import embodiment_wall_profile_screen as s


def sources():
    return (s.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json",s.prior.CONTROL_SHA),
            s.prior.ref.frozen("embodiment-wall-adoption-profile-v1.json",s.PROFILE_SHA))


def test_candidate_screen_selects_without_replay_outcomes():
    control,profiles=sources()
    grid,picks=s.screen(control,profiles)
    assert len(grid)==14 and [(p["advance"],p["deferral"]) for p in picks]==[(.02,.04),(.03,.05)]
    base=control["cases"][0]["rigid"]["transfer_rms_m"]
    first=profiles["cases"][0]["trial"]["rigid"]["transfer_rms_m"]
    for p in picks:
        assert abs(p["predicted_tracking_margin_m"]-(s.prior.TRACKING_CAP-(base+.4*(first-base))))<1e-15
        assert p["fractions"][1]==2/3 and p["fractions"][-1]==1


def test_frozen_simulations_keep_caps_and_prefix():
    d=json.loads((s.prior.ref.ROOT/"embodiment-wall-profile-screen-v1.json").read_bytes())
    control,profiles=sources()
    grid,picks=s.screen(control,profiles)
    assert grid==d["screen"] and len(d["cases"])==2
    for case,p in zip(d["cases"],picks,strict=True):
        r=case["trial"]
        assert case["profile"]==p and r["sample_count"]==768
        assert r["prefix_sha256"]==control["cases"][0]["prefix_sha256"] and case["matched_prefix_and_fit_verified"]
        assert case["verdict"]==s.prior.verdict(r,control)
        assert case["measured_reserve_surplus_nm_rad"]==r["support"]["effective_margin_nm_rad"]-36500
        assert case["verdict"]["all_pass"]
        assert r["rigid"]["dwell_pass"] and not r["rigid"]["clip_count"]
        assert r["rigid"]["transfer_rms_m"]<=.008420
        assert r["support"]["effective_margin_nm_rad"]>=36500
        assert r["common_support_peaks"]["displacement_m"]["displacement_m"]<=1e-6
        assert control["worst_manufactured_mass_kg"]<=.79 and d["nominal_nm_rad"]==2030000
