from fractions import Fraction
import json

from projects.manipulator import embodiment_fixture_section_wall_transfer as s


def synthetic(high=None, samples=768):
    return dict(plant_section_mm=(80,100,6.10), peaks={}, outcome=dict(
        task_sha256=s.TASK_SHA, updates_to_adopt=3, sample_count=samples, prefix_count=98, prefix_sha256="prefix",
        structure=dict(finite_solution=True, minimum_nm_rad=100., maximum_nm_rad=high),
        run=dict(status="completed" if samples==768 else "sampled_joint_travel_violation",
                 criterion=dict(ever_qualified=True), clip_counts=[0]*6, transfer_position_rms_m=.0002)))


def test_upper_bound_and_incomplete_transfer_prevent_pass():
    complete=s.summarize(synthetic(),3,50000.)
    assert complete["joint_pass"] and complete["stiffness_interval_nm_rad"]==[100.,None]
    constrained=s.summarize(synthetic(49999.),3,50000.)
    assert constrained["effective_margin_nm_rad"]>s.FLOOR and not constrained["nominal_upper_pass"]
    assert not constrained["joint_pass"]
    failed=s.summarize(synthetic(samples=95),3,50000.)
    assert failed["reserve_pass"] is None and not failed["joint_pass"]


def test_archived_rating_transfer_and_sampled_peaks():
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-transfer-v1.json").read_bytes())
    assert data["station01_resize_sha256"]==s.SOURCE and data["task_sha256"]==s.TASK_SHA
    assert [(r["updates"],r["nominal_nm_rad"]) for r in data["cases"]]==s.frozen_ratings()
    a,b=data["cases"]
    assert data["common_prefit_history_and_fit_verified"]
    assert a["prefit_prefix_sha256"]==b["prefit_prefix_sha256"] and a["run"]["fit"]==b["run"]["fit"]
    for r in (a,b):
        assert r["sample_count"]==768 and r["run"]["width_height_wall_mm"]==[80,100,6.10]
        lo,hi=r["stiffness_interval_nm_rad"]
        retained=Fraction(r["nominal_nm_rad"])*9/10
        assert r["reserve_pass"]==(retained>=Fraction(lo)+s.FLOOR and (hi is None or r["nominal_nm_rad"]<=hi))
        assert (r["peaks"]["displacement_m"]["displacement_m"]<=data["budget_m"])==(retained>=lo and (hi is None or retained<=hi))
