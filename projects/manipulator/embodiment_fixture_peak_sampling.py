"""Decimate one frozen 192 Hz candidate trace without changing its controller or plant."""
import json

from .embodiment_fixture_tracked_pair import CANDIDATE_SHA, frozen, summarize

FIELDS = {"absolute_root_normal_pa": "signed_root_normal_pa", "tool_bend_m": "tool_bend_m"}


def period_samples(rows):
    if len(rows) != 384 or any(row["tick"] != rows[0]["tick"]+i or row["time_s"] != row["tick"]/192
                               for i,row in enumerate(rows)):
        raise ValueError("Expected 384 consecutive 192 Hz samples")
    results = []
    reference = {}
    for stride in (1, 2, 4):
        for phase in range(stride):
            sites = [row for row in rows if row["tick"] % stride == phase]
            peaks = {}
            for metric, field in FIELDS.items():
                site = max(sites, key=lambda r: abs(r[field]))
                value = abs(site[field])
                if stride == 1:
                    reference[metric] = value
                loss = reference[metric]-value
                peaks[metric] = dict(value=value, shortfall=loss,
                                     shortfall_fraction=loss/reference[metric] if reference[metric] else None,
                                     witness=site)
            results.append(dict(sample_rate_hz=192//stride, phase_ticks=phase, sample_count=len(sites), peaks=peaks))
    return results


def study():
    trace = frozen("embodiment-fixture-tracked-load-v1.json", CANDIDATE_SHA)
    checked = summarize(trace)
    periods = {}
    for period, start in (("transfer", 0), ("hold", 384)):
        results = period_samples(trace["states"][start:start+384])
        for metric, peak in results[0]["peaks"].items():
            if peak["witness"] != checked["peak_by_period"][period][metric]["witness"]:
                raise ValueError("High-rate witness differs from archive")
        periods[period] = results
    return dict(schema="daedalus.fixture_peak_sampling.v1", task_id=trace["task_id"], split=trace["split"],
                role=trace["role"], protocol=trace["protocol"], velocity_phase=trace["velocity_phase"],
                source_sha256=CANDIDATE_SHA, trace_sha256=checked["trace_sha256"], periods=periods,
                scope="Decimation of the same 192 Hz equivalent-static samples. A phase is the global "
                      "plant tick modulo the stride. Earliest tied peak retained. Transfer [0,2) and hold "
                      "[2,4) are separate. Shortfall is relative to the sampled reference. Physical and "
                      "continuous-time peak loads remain unknown.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
