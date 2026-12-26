import pytest

from scripts.compare_app_process_identity import review


def fixture(target_memory):
    def proc(pid, token, memory):
        return dict(pid=pid, start_token=token, used_mib=memory)
    return dict(schema="daedalus.app_process_snapshots.v1", run_id="synthetic",
                device_id="synthetic", source_sha256="0"*64, target=dict(pid=42,start_token="first"),
                run_start_s=1., run_end_s=2., expected_interval_s=.25, samples=[
                    dict(t_s=0., device_used_mib=128, complete=True, processes=[]),
                    dict(t_s=1., device_used_mib=512, complete=True,
                         processes=[proc(42,"first",target_memory),proc(7,"other",512-target_memory)]),
                    dict(t_s=1.25, device_used_mib=512, complete=True, processes=[proc(42,"reused",400)]),
                    dict(t_s=1.5, device_used_mib=512, complete=False, processes=[]),
                    dict(t_s=2., device_used_mib=128, complete=True, processes=[])])


def test_device_peak_does_not_identify_process():
    a, b = review(fixture(384)), review(fixture(64))
    assert a["device_summary"]["observed_device_peak_mib"] == b["device_summary"]["observed_device_peak_mib"] == 512
    assert a["observed_target_peak_mib"] == 384
    assert b["observed_target_peak_mib"] == 64
    assert a["known_target_samples"] == 2
    assert a["unknown_target_samples"] == 1


def test_duplicate_pid_rejected():
    r = fixture(64)
    r["samples"][1]["processes"].append(dict(pid=42,start_token="another",used_mib=1))
    with pytest.raises(ValueError):
        review(r)
