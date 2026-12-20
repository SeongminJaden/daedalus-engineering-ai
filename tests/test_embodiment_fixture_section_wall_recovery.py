import json
import pytest
from projects.manipulator import embodiment_fixture_section_wall_recovery as s


def original():
    data=s.ref.frozen("embodiment-fixture-section-adoption-high-v1.json",s.HIGH_SHA)
    return next(r["three_updates"] for r in data["cases"] if r["indicated_mm"]==5.88 and r["velocity_phase"]==0.)


def test_verified_lower_does_not_guarantee_upper_and_reject_changed_prefix():
    r=original()
    nominal=2066432.
    out=dict(task_sha256=s.TASK_SHA,updates_to_adopt=3,run=r["run"],sample_count=768,prefix_sha256=r["prefix_sha256"],
             structure=dict(finite_solution=True,minimum_nm_rad=r["required_stiffness_nm_rad"],maximum_nm_rad=nominal-1))
    peaks=[r["peaks"],r["peaks"]]
    assert not s.verify(out,peaks,r,nominal,0.)["passes_resized_support"]
    out["structure"]["maximum_nm_rad"]=nominal
    assert s.verify(out,peaks,r,nominal,0.)["passes_resized_support"]
    with pytest.raises(ValueError,match="prefix"):
        s.verify(dict(out,prefix_sha256="altered"),peaks,r,nominal,0.)


def test_recovered_archive_leaves_other_readings_unassessed():
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-recovery-v1.json").read_bytes())
    assert data["remaining_unassessed_cases"]==[[5.9,0.],[5.9,.5],[5.92,0.],[5.92,.5]]
    assert {c["velocity_phase"] for c in data["cases"]}=={0.,.5}
    for row in data["cases"]:
        lo,hi=row["interval_nm_rad"]
        assert lo>0 and (hi is None or data["nominal_nm_rad"]<=hi)
        assert row["passes_resized_support"] and row["effective_margin_nm_rad"]>=data["required_effective_margin_nm_rad"]
        assert row["resized_peaks"]["displacement_m"]["displacement_m"]<=data["budget_m"]
        assert row["archived_run_and_original_peaks_verified"] and not row["full_trace_hash_verified"]
