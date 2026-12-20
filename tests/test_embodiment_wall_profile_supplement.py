from copy import deepcopy

import pytest

from projects.manipulator import embodiment_wall_profile_supplement as extra
from projects.manipulator import embodiment_wall_profile_tolerance as tolerance


def test_checkpoint_and_frame():
    base, supplemental = extra.single.checkpoint(), extra.checkpoint()
    record = extra.verified_record(base, supplemental)
    assert record["source_sha256"] == extra.PRIMARY_SHA
    assert record["metrics"]["forearm_mass_kg"] < base["records"][0]["metrics"]["forearm_mass_kg"]
    assert supplemental["trial"]["sample_count"] == 768
    assert supplemental["torque_wall_mm"] == 5.92
    assert supplemental["predictor_and_estimator_wall_mm"] == 5.90
    assert not any(r["wall_mm"] == 5.92 for r in base["records"])
    modified = deepcopy(supplemental)
    modified["assignment"] = "matched"
    with pytest.raises(ValueError, match="digest"):
        extra.verified_record(base, modified)
    base["limits"]["loss_fraction"] = 0.
    with pytest.raises(ValueError, match="Incompatible"):
        extra.verified_record(base, supplemental)


@pytest.mark.parametrize("status,expected", [("pass", "unknown"), ("fail", "infeasible")])
def test_partial_evidence_cannot_qualify(monkeypatch, status, expected):
    base = extra.single.checkpoint()
    record = dict(base["records"][0], station="panel_rows-01", wall_mm=5.92, assignment="torque_only",
                  velocity_phase=.5, status=status, failure_reasons=[] if status == "pass" else ["torque_clipping"],
                  source_file=extra.PRIMARY, source_sha256=extra.PRIMARY_SHA)
    monkeypatch.setattr(extra, "verified_record", lambda evidence, archive: record)
    report = tolerance.select(base, [(5.94, .02)], supplement={})
    candidate, = report["candidates"]
    assert candidate["status"] == expected
    lower = candidate["samples"][0]
    assert len(lower["unknowns"]) == 7
    assert bool(lower["failures"]) == (status == "fail")
    assert lower["constraints"]["transfer_rms_mm"]["witnesses"] == [
        {k: record[k] for k in extra.single.grid.KEYS}]
    assert not report["selected_scenarios"]


def test_frozen_failure_resolves_lighter_offer():
    base = extra.single.checkpoint()
    assert tolerance.select(base)["status"] == "unknown"
    result = tolerance.select(base, supplement=extra.checkpoint())
    assert result["selected_scenarios"] == [dict(nominal_wall_mm=5.96, tolerance_mm=.02)]
    assert [r["status"] for r in result["candidates"]] == ["infeasible", "feasible", "unknown"]
    lower = result["candidates"][0]["samples"][0]
    assert len(lower["unknowns"]) == 7
    assert lower["constraints"]["effective_margin_nm_rad"]["signed_margin"] == pytest.approx(-415.537128)
    assert lower["failures"][0]["details"] == ["insufficient_lower_margin"]
