"""Joint-side mechanical work and sampled power from the two-task episode dataset."""
import json
import math

from . import embodiment_annular_arbor_dataset as dataset
from . import embodiment_station_joint_work as work


io = dataset.io
SOURCE = ("embodiment-annular-arbor-dataset-v1.json",
          "493e9d85b3494f5457cfd30326a22fe4b3c7ae8db0e382f7d3ac037cb3e1e2cc")


def summarize(samples, identity):
    run = dict(trace=samples, trace_sha256=identity, stop=None, checks={"completed": True}, ticks=len(samples)-1)
    summary = work.summarize(run)["metrics"]
    peaks = [0.] * 6
    net_peak = 0.
    for tick, (a, b) in enumerate(zip(samples, samples[1:])):
        if a["time_s"] != tick/32 or b["time_s"] != (tick+1)/32:
            raise ValueError("Unexpected controller sampling time")
        torque = a["command"]["applied_nm"]
        for endpoint in (a, b):
            power = [t*v for t, v in zip(torque, work.six(endpoint["qd_rad_s"]), strict=True)]
            peaks = [max(p, abs(x)) for p, x in zip(peaks, power)]
            net_peak = max(net_peak, abs(math.fsum(power)))
    for axis, peak in zip(summary["axes"], peaks):
        axis["sampled_peak_abs_power_w"] = peak
    summary["sampled_peak_abs_net_power_w"] = net_peak
    summary["sampled_peak_abs_single_joint_power_w"] = max(peaks)
    return summary


def combine(parts):
    return {**{k: math.fsum(p[k] for p in parts) for k in ("duration_s", "net_j", "positive_interval_j", "absorbed_interval_j")},
            **{k: max(p[k] for p in parts) for k in ("sampled_peak_abs_net_power_w", "sampled_peak_abs_single_joint_power_w")}}


def report(root=io.ROOT):
    doc = io.read(root, *SOURCE)
    if io.encode(doc) != io.encode(dataset.export(root)):
        raise ValueError("Unverified dataset lineage")
    unique = {identity: summarize(trace["samples"], identity) if trace["checks"]["completed"] else None
              for identity, trace in doc["traces"].items()}
    tasks = {}
    comparisons = {}
    for identity, episode in doc["episodes"].items():
        ids = episode["task_traces"]
        parts = [unique[h] for h in ids]
        key = "/".join((episode["arm"], episode["task"], episode["reference"]))
        metrics = combine(parts) if parts and all(parts) and episode["status"] == "passed" else None
        tasks[key] = dict(episode_id=identity, traces=ids, original_status=episode["status"], metrics=metrics)
    for arm in doc["designs"]:
        base, segmented = [tasks[f"{arm}/annular/{ref}"]["metrics"] for ref in ("endpoint", "segmented")]
        comparisons[arm] = {k: segmented[k]-base[k] for k in base} if base and segmented else None
    return dict(schema="daedalus.annular-reference-work.v1", source=dict([SOURCE]), group=doc["group"],
                unique_traces=unique, task_movements=tasks, segmented_minus_endpoint=comparisons,
                method="Applied joint torque (N m) at row i is held for eight 256 Hz plant substeps until row i+1. "
                       "Signed work (J) equals torque times achieved angular displacement (rad). Positive and absorbed "
                       "work split each joint interval; reversals inside a tick are unresolved. Power (W) uses the "
                       "same held torque times achieved joint speed (rad/s) at both ends, capturing both sides of "
                       "command switches. The absolute net peak sums simultaneous signed powers across axes. "
                       "Intra-tick peaks, electric consumption, drive losses and thermal load are unmeasured. "
                       "Comparisons exclude shared setup and apply to two-second movements.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True, allow_nan=False))
