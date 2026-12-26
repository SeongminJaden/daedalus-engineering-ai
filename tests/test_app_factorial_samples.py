from copy import deepcopy
import pytest

from scripts.review_app_factorial_samples import audit, review, CASES, sources


def test_synthetic_contrasts_and_missing_case():
    result = audit()
    assert result["complete"]["contrasts"]["interaction_mib"] == 25
    assert result["incomplete"]["contrasts"] is None
    assert len(result["incomplete"]["missing"]) == 1
    assert len(set(sources().values())) == len(CASES)


def test_duplicate_source_rejected():
    row = dict(copies=1,process_identity_verified=True,samples=dict(
        schema="daedalus.app_gpu_samples.v1",run_id="a",device_id="gpu",
        source_sha256=sources()[CASES[0]],run_start_s=1.,run_end_s=2.,
        expected_interval_s=.25,samples=[dict(t_s=1.,device_used_mib=10,process_used_mib=5)]))
    with pytest.raises(ValueError):
        review([row,deepcopy(row)])
