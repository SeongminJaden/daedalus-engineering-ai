import copy
import pytest

from scripts.summarize_app_gpu_samples import summarize


def fixture():
    return dict(schema="daedalus.app_gpu_samples.v1", run_id="synthetic-control",
                source_sha256="a"*64, device_id="synthetic-device",
                run_start_s=1., run_end_s=2., expected_interval_s=.25,
                samples=[dict(t_s=t, device_used_mib=d, process_used_mib=p)
                         for t,d,p in [(0., 100, 0), (.5, 104, 0), (1., 130, 20),
                                       (1.25, 140, 30), (1.75, 135, None), (2., 105, 0)]])


def test_sampled_peak_and_gaps():
    result = summarize(fixture())
    assert result["idle_device_median_mib"] == 102
    assert result["observed_device_peak_mib"] == 140
    assert result["observed_device_delta_mib"] == 38
    assert result["observed_process_peak_mib"] == 30
    assert result["flags"] == ["process_memory_incomplete"]
    record = fixture()
    record["samples"] = [record["samples"][2]]
    result = summarize(record)
    assert result["idle_device_median_mib"] is None
    assert set(result["flags"]) == {"missing_idle_baseline", "missing_post_sample", "sampling_gap"}


def test_invalid_samples_rejected():
    for mutation in ("duplicate", "negative", "nan", "process"):
        record = copy.deepcopy(fixture())
        if mutation == "duplicate":
            record["samples"][1]["t_s"] = 0
        elif mutation == "negative":
            record["samples"][0]["device_used_mib"] = -1
        elif mutation == "nan":
            record["samples"][0]["t_s"] = float("nan")
        else:
            record["samples"][0]["process_used_mib"] = 101
        with pytest.raises(ValueError):
            summarize(record)
