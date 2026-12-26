"""Screen synthetic GPU pulse detection under sampling jitter and dropout."""
import json
import random

from scripts import screen_app_sampling_alias as alias
from scripts.summarize_app_gpu_samples import summarize

TRIALS = 1000
INTERVALS = (100, 250)
DURATION = 30


def trial(interval, phase, jitter, dropout, seed):
    if (type(interval) is not int or not 1 <= interval <= 1000
            or type(phase) is not int or not 0 <= phase < interval
            or type(jitter) is not int or not 0 <= jitter < interval/2
            or not 0 <= dropout <= 1):
        raise ValueError("Invalid sampling scenario")
    rng = random.Random(seed)
    samples = [dict(t_s=0., device_used_mib=alias.BASE_MIB, process_used_mib=0)]
    for t in range(1000+phase, 2000, interval):
        t += rng.randint(-jitter, jitter)
        if not 1000 <= t < 2000 or rng.random() < dropout:
            continue
        high = 1500 <= t < 1500+DURATION
        samples.append(dict(t_s=t/1000, device_used_mib=alias.PEAK_MIB if high else alias.BASE_MIB,
                            process_used_mib=alias.PEAK_MIB-alias.BASE_MIB if high else 0))
    samples.append(dict(t_s=2., device_used_mib=alias.BASE_MIB, process_used_mib=0))
    result = summarize(dict(schema="daedalus.app_gpu_samples.v1", run_id="synthetic-jitter",
                            device_id="synthetic-device", source_sha256="0"*64,
                            run_start_s=1., run_end_s=2., expected_interval_s=interval/1000,
                            samples=samples))
    return dict(detected=result["observed_device_peak_mib"] == alias.PEAK_MIB,
                gap_flag="sampling_gap" in result["flags"])


def audit():
    rows = []
    for interval in INTERVALS:
        for jitter, dropout in ((0, 0.), (20, .2)):
            results = []
            for seed in range(TRIALS):
                phase = random.Random(seed).randrange(interval)
                results.append(trial(interval, phase, jitter, dropout, seed+TRIALS))
            rows.append(dict(interval_ms=interval, jitter_ms=jitter, dropout_probability=dropout,
                             trials=TRIALS, detected=sum(r["detected"] for r in results),
                             gap_flags=sum(r["gap_flag"] for r in results)))
    return dict(schema="daedalus.app_sampling_jitter.v1", pulse_duration_ms=DURATION,
                baseline_mib=alias.BASE_MIB, pulse_peak_mib=alias.PEAK_MIB, rows=rows,
                scope="Synthetic rectangular pulse with uniform integer phase and independent "
                "uniform timestamp jitter and sample dropout. These assumptions do not describe "
                "a measured GPU or establish APP performance.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
