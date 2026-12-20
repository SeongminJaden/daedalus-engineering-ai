import json

import pytest

from scripts.deep_jaw_asymmetric import clearance, plan, study


def test_constrained_gate_bounds_and_blocked_case():
    boxes = [[0.,.6e-6,-.0007,-.0003],[.6e-6,1e-6,.0003,.0007]]
    # At large slope the narrower lane bounds twice the square half-width.
    result = plan(boxes,.3e-6,.0004,.01)
    assert result["square_supremum_nm"] == pytest.approx(50.)
    assert result["verified_half_width_nm"] == pytest.approx(49.5)
    assert plan(boxes,.3e-6,.0008,.01) is None
    with pytest.raises(ValueError):
        plan(boxes[::-1],.3e-6,.0004,.01)


def test_shifted_controls_agree_with_analytic_limit():
    archive = json.loads((clearance.compare.ROOT/"workcell-deep-jaw-asymmetric-v1.json").read_bytes())
    report = study()
    assert len(report["results"]) == len(archive["results"]) == 8
    for row,ref in zip(report["results"],archive["results"],strict=True):
        a,b = row["gate_edges_fraction"]
        assert row["original_path_clear"] == (a==b==.5)
        candidate = row.pop("replanned")
        expected = ref.pop("replanned")
        assert row == ref
        if a != b:
            assert candidate is expected is None
            continue
        slope = row["slope_um_per_mm"]/1000
        # 10% extra slope allows 0.03 aperture widths of additional travel.
        bound = .03*row["width_um"]*1000/(2+2*slope)
        assert candidate["square_supremum_nm"] == pytest.approx(bound)
        for name in ("square_supremum_nm","verified_half_width_nm"):
            assert candidate[name] == pytest.approx(expected[name],rel=1e-10)
        for p,q in zip(candidate["path_zx_m"],expected["path_zx_m"],strict=True):
            assert p == pytest.approx(q,abs=1e-16)
