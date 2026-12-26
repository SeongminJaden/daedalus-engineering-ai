"""Select a gauge on reed-switch actuator work and score its fixed first-mark key-tray transfer."""
import math

from . import embodiment_key_tray_dataset as tray

reed = tray.horizon
CAPS = dict(deadline_s=3.0, mass_kg=1.33, requested_nm=4.0, stress_pa=95000.0)
OBJECTIVE = "sum_absolute_joint_interval_work_j"


def joint_work(trace):
    """The recorded applied torque is constant through the eight plant substeps."""
    positive = [0.0] * 6
    negative = [0.0] * 6
    if len(trace) != 17 or trace[-1]["command"] is not None:
        raise ValueError("Expected one complete 16-tick task mark")
    for i, row in enumerate(trace):
        if row["tick"] != i or row["time_s"] != i / 32:
            raise ValueError("Unexpected controller clock")
        if len(row["q_rad"]) != 6 or not all(map(math.isfinite, row["q_rad"])):
            raise ValueError("Invalid achieved joint state")
    for previous, current in zip(trace, trace[1:]):
        tau = previous["command"]["applied_nm"]
        if len(tau) != 6 or not all(map(math.isfinite, tau)):
            raise ValueError("Invalid applied torque")
        for j, torque in enumerate(tau):
            work = torque * (current["q_rad"][j] - previous["q_rad"][j])
            positive[j] += max(work, 0.)
            negative[j] += min(work, 0.)
    return dict(joint_positive_interval_work_j=positive, joint_negative_interval_work_j=negative,
                net_work_j=sum(positive) + sum(negative),
                sum_absolute_joint_interval_work_j=sum(positive) - sum(negative))


def assess(record):
    body = record["receipt"]["body"]
    phase = record["phases"]["mark_1"]
    leg = record["legs"][0]
    run = leg["run"]
    score = reed.score(record, 1, CAPS)
    if (tray.digest(body) != record["receipt"]["sha256"] or record["rates_hz"] != [32, 256]
        or tray.digest(record["release"]) != body["release_sha256"] or leg["start"] != record["release"]
        or leg["goal_m"] != [x / 1000 for x in body["goals_mm"][0]] or leg["status"] != phase["status"]):
        raise ValueError("First-mark identity mismatch")
    trace_id = phase.get("trace_sha256")
    work = None
    if run is not None:
        if tray.digest(run["trace"]) != trace_id or run["trace_sha256"] != trace_id:
            raise ValueError("Trace identity mismatch")
        if run["stop"] is None:
            work = joint_work(run["trace"])
    return dict(score=score, work=work, trace_sha256=trace_id, source_status=leg["status"],
                design_sha256=body["design_sha256"], release_sha256=body["release_sha256"],
                policy_sha256=body["policy_sha256"], goal_mm=body["goals_mm"][0])


def choice(rows):
    eligible = [w for w, row in rows.items() if row["score"]["status"] == "feasible" and row["work"] is not None]
    return min(eligible, key=lambda w: (rows[w]["work"][OBJECTIVE], rows[w]["score"]["measured"]["mass_kg"], w),
               default=None)


def read(pins):
    return {w: assess(tray.dataset.pinned(tray.dataset.ROOT / file, sha)) for w, (file, sha) in pins.items()}


def audit():
    development = read(reed.PINS)
    chosen = choice(development)
    decision = dict(caps=CAPS, objective=OBJECTIVE, tie_break=["mass_kg", "wall_mm"],
                    selected=chosen, sources=reed.PINS, candidates=development)
    seal = tray.digest(decision)
    target = read(tray.PINS)
    for wall, dev in development.items():
        if (any(dev[k] != target[wall][k] for k in ("design_sha256", "release_sha256", "policy_sha256"))
            or dev["goal_mm"] == target[wall]["goal_mm"]):
            raise ValueError("Incompatible transfer identity")
    oracle = choice(target)
    eligible = chosen is not None and target[chosen]["score"]["status"] == "feasible"
    regret = (target[chosen]["work"][OBJECTIVE] - target[oracle]["work"][OBJECTIVE]
              if eligible and oracle is not None else None)
    return dict(schema="daedalus.mark_work_transfer.v1", development=decision, decision_sha256=seal,
                evaluation=dict(sources=tray.PINS, candidates=target, selected_status=target[chosen]["score"]["status"]
                                if chosen else "abstained", observed_oracle=oracle, feasible_regret_j=regret),
                scope="Retrospective synthetic first marks at 200 g. Commissioning enters gates only. "
                      "Absolute interval work can hide within-tick sign changes and does not measure electrical energy.")


if __name__ == "__main__":
    print(tray.dataset.prior.encoded(audit()), end="")
