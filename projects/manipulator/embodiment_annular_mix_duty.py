"""Per-axis joint torque duty over mixtures of separately initialized task instances."""
import json
import math

from . import embodiment_annular_reference_work as work


io = work.io
SOURCE = ("embodiment-annular-reference-work-v1.json",
          "5694515c595030549979fc1de6c988d9ec2cfef5f3911056593597f1adc53d50")


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def moments(trace_ids, traces):
    if not trace_ids or len(set(trace_ids)) != len(trace_ids):
        raise ValueError("Missing or duplicated task phase")
    phases = [traces[i] for i in trace_ids]
    if any(p is None for p in phases):
        raise ValueError("Missing completed phase")
    duration = math.fsum(p["duration_s"] for p in phases)
    integrals = [math.fsum(p["duration_s"] * p["axes"][j]["rms_applied_nm"]**2 for p in phases)
                 for j in range(6)]
    return dict(duration_s=duration, integral_nm2_s=integrals, trace_ids=trace_ids)


def envelope(arbor, index, low=0., high=1.):
    """Bounds over an interval of indexing fractions by task count, endpoints included."""
    if not all(finite(x) for x in (low, high)) or not 0 <= low <= high <= 1:
        raise ValueError("Index count fraction bounds must be ordered and within [0, 1]")
    for p in (arbor, index):
        values = p["integral_nm2_s"]
        if (not finite(p["duration_s"]) or p["duration_s"] <= 0 or not isinstance(values, (tuple, list))
                or len(values) != 6 or any(not finite(v) or v < 0 for v in values)):
            raise ValueError("Expected positive duration and six nonnegative finite torque integrals")

    def point(f):
        t = (1-f)*arbor["duration_s"] + f*index["duration_s"]
        rms = [math.sqrt(((1-f)*a + f*b)/t)
               for a, b in zip(arbor["integral_nm2_s"], index["integral_nm2_s"])]
        return dict(index_count_fraction=f, mean_active_duration_s=t,
                    index_active_time_fraction=f*index["duration_s"]/t, rms_nm=rms)

    ends = [point(low), point(high)]
    bounds = [dict(axis=j+1, min_nm=min(e["rms_nm"][j] for e in ends), max_nm=max(e["rms_nm"][j] for e in ends))
              for j in range(6)]
    return dict(endpoints=ends, midpoint=point((low+high)/2), axes=bounds)


def report(root=io.ROOT):
    archive = io.read(root, *SOURCE)
    data = io.read(root, *work.SOURCE)
    if archive["source"] != dict([work.SOURCE]) or archive["group"] != data["group"]:
        raise ValueError("Different trace cohort")
    phases = {}
    for e in data["episodes"].values():
        if e["status"] != "passed":
            raise ValueError("Incomplete cohort: cannot report all task mixes")
        phases[e["arm"], e["reference"]] = e
    results = {}
    for arm in data["designs"]:
        arbor = moments(phases[arm, "radial_endpoint"]["task_traces"], archive["unique_traces"])
        for ref in ("endpoint", "segmented"):
            ep = phases[arm, ref]
            for setup in (False, True):
                traces = (ep["setup_traces"] if setup else []) + ep["task_traces"]
                index = moments(traces, archive["unique_traces"])
                key = "/".join((arm, ref, "with_index_setup" if setup else "task_only"))
                results[key] = dict(arbor=arbor, index=index, all_mixes=envelope(arbor, index))
    return dict(schema="daedalus.annular-arbor-mix-duty.v1", sources=dict([SOURCE, work.SOURCE]),
                results=results, method="Mix fraction is indexing instances divided by total instances. "
                "Each squared RMS is the ratio of weighted torque-squared time integrals to weighted active "
                "durations. This ratio of affine functions has constant derivative sign or is constant, so "
                "each axis attains its extrema at the interval endpoints. Applied torque is held per 32 Hz "
                "controller interval. Indexed setup adds the achieved approach and hold once per indexing "
                "instance. Both tasks start separately. Reset/return, idle and base commissioning are omitted. "
                "This estimates mechanical torque duty for the represented phases. No winding temperature, "
                "drive efficiency, continuous-duty rating or sustainable repetition rate was measured.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
