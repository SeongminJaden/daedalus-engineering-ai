import pytest

from scripts.screen_app_clock_alignment import audit, review


def test_boundary_uncertainty_and_no_extrapolation():
    r = audit()["review"]
    assert [x["status"] for x in r["rows"]] == ["inactive", "ambiguous", "active", "ambiguous", "outside_sync_range"]
    assert r["certain_active_sample_peak_mib"] == 256
    assert r["possible_active_sample_peak_mib"] == 768
    assert r["unmapped_samples"] == 1


def test_bad_anchors_rejected():
    with pytest.raises(ValueError):
        review(dict(schema="daedalus.app_clock_alignment.v1", source_sha256="0"*64,
                    run_start_cpu_s=1., run_end_cpu_s=2., samples=[],
                    anchors=[dict(gpu_s=1., cpu_s=1., uncertainty_s=.5),
                             dict(gpu_s=2., cpu_s=2., uncertainty_s=.5)]))
