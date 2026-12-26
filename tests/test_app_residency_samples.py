import json
import pytest

from scripts import compare_app_residency_samples as compare
from tests.test_app_gpu_samples import fixture


def test_pinned_source_and_sample_scope():
    record = fixture()
    row = json.loads(compare.REPORT.read_text())["rows"][0]
    record["source_sha256"] = row["sha256"]
    result = compare.compare(record, 2)
    assert result["source"] == row["name"]
    assert result["modeled_packed_and_mip_mib"] == row["two_independent_copies_bytes"]/1024**2
    assert result["status"] == "manual_review_only"
    assert result["sample_summary"]["observed_device_peak_mib"] == 140


def test_unknown_source_and_copy_count_rejected():
    with pytest.raises(ValueError, match="pinned"):
        compare.compare(fixture(), 1)
    with pytest.raises(ValueError, match="copies"):
        compare.compare(fixture(), 3)
