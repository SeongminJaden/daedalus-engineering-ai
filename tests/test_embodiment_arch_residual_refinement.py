import json
import pytest
from projects.manipulator import embodiment_arch_residual_refinement as study


def test_reference_identity_guard():
    src=study.prior.base.retime.policy.segments.load(*study.SOURCE)
    with pytest.raises(ValueError,match="Changed design"):
        study.evaluate((dict(src["cases"][0],path_sha256="wrong"),src["segment_s"]))


def test_all_grids_preserve_control_clock_and_reference_outcomes():
    data=json.loads((study.prior.previous.adapter.ROOT/"embodiment-arch-residual-refinement-v1.json").read_text())
    src=study.prior.base.retime.policy.segments.load(*study.SOURCE)
    assert data["source_sha256"]==study.SOURCE[1] and data["fit_sha256"]==src["fit_sha256"]
    for case,parent in zip(data["cases"],src["cases"],strict=True):
        assert case["source_run_sha256"]==study.prior.bc._digest(parent["run"])
        assert [r["run"]["plant_hz"] for r in case["rates"]]==[400,800,1600]
        for rate in case["rates"]:
            run=rate["run"]
            assert [c["time_s"] for c in run["commands"]]==[c["time_s"] for c in parent["run"]["commands"]]
            assert [s["time_s"] for s in run["sites"]]==[s["time_s"] for s in parent["run"]["sites"]]
            assert rate["max_elbow_residual_nm"]<1e-8
            assert rate["sample_count"]>0
            if run["plant_hz"]==800:
                assert [s["error_m"] for s in run["sites"]]==pytest.approx([s["error_m"] for s in parent["run"]["sites"]],abs=1e-12)
