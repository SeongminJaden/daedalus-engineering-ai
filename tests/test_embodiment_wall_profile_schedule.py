import json
import pytest
from projects.manipulator import embodiment_wall_profile_schedule as s


def inputs():
    ref=s.phase.bias.prior.ref
    old=ref.frozen("embodiment-wall-profile-support-v1.json",s.SUPPORT_SHA)
    src=old["source_sha256"]
    p=ref.frozen("embodiment-wall-profile-assignment-phase-v1.json",src["phase"])
    return (ref.frozen("embodiment-wall-profile-screen-v1.json",src["matched"])["cases"],
            ref.frozen("embodiment-wall-profile-torque-v1.json",src["torque_only"])["cases"],
            next(c["half_trial"] for c in p["cases"] if c["assignment"]=="torque_only"))


def test_screen_selects_smallest_buffered_change_and_retains_misses():
    args=inputs()
    rows,pick=s.screen(*args,.00842,36500)
    assert len(rows)==5 and pick==rows[2]
    assert pick["fractions"]==pytest.approx([1/3+.06,2/3,.92,1.])
    assert rows[1]["estimated_torque_half_reserve_surplus_nm_rad"]<1000
    assert s.screen(*args,0.,36500)[1] is None
    assert s.screen(*args,.00842,1e7)[1] is None


def test_archive_preserves_both_replays_and_original_caps():
    ref=s.phase.bias.prior.ref
    report=json.loads((ref.ROOT/"embodiment-wall-profile-schedule-v1.json").read_bytes())
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",report["source_sha256"]["limits"])
    assert report["nominal_nm_rad"]==2030000 and report["required_margin_nm_rad"]==36500
    assert [(c["assignment"],c["velocity_phase"]) for c in report["cases"]]==[("torque_only",.5),("matched",0.)]
    for c in report["cases"]:
        assert c["verified_prefix_and_fit"] and c["verdict"]==s.phase.bias.prior.verdict(c["trial"],control)
    assert report["both_replays_pass"]==all(c["verdict"]["all_pass"] for c in report["cases"])
