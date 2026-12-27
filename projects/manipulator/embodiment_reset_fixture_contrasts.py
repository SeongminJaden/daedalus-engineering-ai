"""Separate two conditional changes in the matched-clock indicator/relay records."""
from . import embodiment_task_reset_transfer as split

MATCHED = ("embodiment-matched-clock-transfer-v1.json",
           "9d2ed98c161d13c897f78aecac0803527ba46aafd824cc2f5a25c24a6b23d974")
METRICS = ("requested_nm", "stress_pa", "tracking_m")


def difference(before, after):
    return {k: after[k] - before[k] if before.get(k) is not None and after.get(k) is not None else None
            for k in METRICS}


def bridge(branch, original, reset, relay, yaw_relay, indicator_goal):
    result = branch["result"]
    state = branch["release"]
    receipt = result["assessment"]
    run = result["run"]
    release = split.digest(state)
    if (original["identity"] != branch["identity"] or branch["release_sha256"] != release
            or release != result["release_sha256"] or release != yaw_relay["release_sha256"]
            or original["release"] == release or receipt["goal_m"] != indicator_goal
            or relay["start"] != dict(identity=branch["identity"], release_sha256=release)
            or reset["ticks"] != [64, 16, 64] or original["ticks"] != 64 or yaw_relay["evaluation_ticks"] != 64):
        raise ValueError("Unmatched design, fixture, release or clock")
    if run is None:
        if receipt["metrics"] is not None or receipt["trace_sha256"] is not None:
            raise ValueError("Unobserved metrics")
    else:
        if (run["ticks"] != 64 or len(run["trace"]) != 65
                or any(run["trace"][0][k] != v for k, v in state.items())
                or split.digest(run["trace"]) != receipt["trace_sha256"]
                or run["trace_sha256"] != receipt["trace_sha256"]):
            raise ValueError("Unmatched indicator trace")
    def cell(metrics, passed, trace, start):
        return dict(metrics={k: metrics.get(k) for k in METRICS}, physical_passed=passed,
                    trace_sha256=trace, release_sha256=start)

    a = cell(original["metrics"], original["passed"], original["task_trace"], original["release"])
    b = cell(receipt["metrics"] or {}, receipt["passed"], receipt["trace_sha256"], release)
    r = yaw_relay["evidence"]
    c = cell(r["metrics"], r["passed"], r["task_trace"], release)
    return dict(identity=branch["identity"], original_indicator=a, yaw_indicator=b, yaw_relay=c,
                original_relay=None, interaction=None,
                reset_change_on_indicator=difference(a["metrics"], b["metrics"]),
                fixture_change_at_yaw_reset=difference(b["metrics"], c["metrics"]))


def audit(root=split.io.choice.ROOT):
    refs = (MATCHED, split.stations.RESET, split.stations.RELAY)
    matched, new, relay = [split.io.read(root, r) for r in refs]
    parent = matched["comparison"]
    dev = parent["development"]
    registration = relay["registration"]["body"]
    reset = new["protocol"]
    task = dev["task"]
    if (reset["task_goal_m"] != task["goal_m"] or registration["limits"] != reset["limits"]
            or registration["caps"] != reset["caps"] or reset["limits"] != matched["trial"]["protocol"]["limits"]
            or reset["caps"] != matched["trial"]["protocol"]["caps"]):
        raise ValueError("Unmatched indicator goal or physical gates")
    receipt = parent["receipts"]["stress_torque_reserve"]
    evaluation = split.evaluate(dev, receipt, new, relay)
    if evaluation != parent["evaluations"]["stress_torque_reserve"]:
        raise ValueError("Changed matched-clock score")
    rows = {}
    for branch, target in zip(new["rows"], relay["rows"], strict=True):
        wall = f'{branch["wall_mm"]:.2f}'
        rows[wall] = bridge(branch, dev["rows"][wall], reset, target, evaluation["scored"][wall], task["goal_m"])
    if set(rows) != {"3.60", "3.66"}:
        raise ValueError("Incomplete paired designs")
    return dict(schema="daedalus.reset_fixture_contrasts.v1", sources=dict(refs), rows=rows,
                payload_kg=reset["load_kg"], ticks=64, rates_hz=reset["rates_hz"],
                goals_m=dict(indicator=task["goal_m"], relay=registration["selected_goal_m"]),
                original_reset_sha256=task["initial_state_sha256"], yaw_reset_sha256=split.digest(reset["reset"]),
                selected_on_original_indicator=receipt["body"]["selected"], reserve_caps=receipt["body"]["caps"],
                scope="Retrospective conditional differences of archived simulation peaks and terminal error. "
                      "Original-reset relay, the reset-by-fixture interaction and full-batch duty are unobserved.")


if __name__ == "__main__":
    print(split.io.choice.encoded(audit()), end="")
