"""Measure phase sensitivity of the GPU sample summary on synthetic pulses."""
import json

from scripts.summarize_app_gpu_samples import summarize

INTERVALS_MS = (100, 250, 1000)
DURATIONS_MS = (10, 30, 100)
BASE_MIB, PEAK_MIB = 128, 512


def trial(interval_ms, duration_ms, phase_ms):
    if (type(interval_ms) is not int or type(duration_ms) is not int or type(phase_ms) is not int
            or not 1 <= interval_ms <= 1000 or not 1 <= duration_ms <= 1000
            or not 0 <= phase_ms < interval_ms):
        raise ValueError("Invalid integer sampling scenario")
    start, end, pulse_start = 1000, 2000, 1500
    times = range(start+phase_ms, end, interval_ms)
    samples = [dict(t_s=0., device_used_mib=BASE_MIB, process_used_mib=0)]
    for t in times:
        high = pulse_start <= t < pulse_start+duration_ms
        samples.append(dict(t_s=t/1000, device_used_mib=PEAK_MIB if high else BASE_MIB,
                            process_used_mib=PEAK_MIB-BASE_MIB if high else 0))
    samples.append(dict(t_s=end/1000, device_used_mib=BASE_MIB, process_used_mib=0))
    summary = summarize(dict(schema="daedalus.app_gpu_samples.v1", run_id="synthetic-pulse",
                             device_id="synthetic-device", source_sha256="0"*64,
                             run_start_s=start/1000, run_end_s=end/1000,
                             expected_interval_s=interval_ms/1000, samples=samples))
    return summary["observed_device_peak_mib"]


def audit():
    rows = []
    for interval in INTERVALS_MS:
        for duration in DURATIONS_MS:
            peaks = [trial(interval, duration, phase) for phase in range(interval)]
            rows.append(dict(interval_ms=interval, duration_ms=duration, phases=len(peaks),
                             detected=sum(p == PEAK_MIB for p in peaks),
                             detection_fraction=sum(p == PEAK_MIB for p in peaks)/len(peaks),
                             observed_peak_range_mib=[min(peaks), max(peaks)]))
    return dict(schema="daedalus.app_sampling_alias.v1", baseline_mib=BASE_MIB, pulse_peak_mib=PEAK_MIB,
                rows=rows, scope="Ideal rectangular synthetic pulses and uniformly enumerated "
                "integer-millisecond sampling phases. Detection fractions apply only to this model, "
                "not real GPU behavior or an APP run.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
