"""Halve the integration step without changing control, latency or scoring."""
import hashlib
import json

from .embodiment_control_rate import matched_metrics
from .embodiment_path_replay import ROOT, qualified_designs, replay

PRIOR = "52e583aa70ff8b087c62c4708a3c09e783229741eb478b9cebf1b61c11239edd"


def study():
    raw = (ROOT/"embodiment-delay-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PRIOR:
        raise ValueError("Unexpected delay archive")
    prior = json.loads(raw)
    cases = []
    for role, choice, arm, design in qualified_designs():
        control = next(c for c in prior["cases"] if c["design_sha256"] == choice["design_sha256"])
        run = replay(arm, design, 16, 10., plant_substeps=4, integrator="rk4", observation_delay_updates=1)
        ticks, (metrics,) = matched_metrics(arm, design, [run])
        delta = None
        if ticks == control["matched_ticks"]:
            delta = metrics["tracking"]["rms_position_m"] - control["one_update_matched_errors"]["tracking"]["rms_position_m"]
        cases.append(dict(role=role, design_sha256=choice["design_sha256"], matched_ticks=ticks,
                          matched_errors=metrics, tracking_rms_change_m=delta, status=run["status"],
                          plant_steps=run["evaluated_plant_steps"], clip_counts=run["clip_steps"],
                          stop_joints=run["stop_joints"], elapsed_s=run["elapsed_s"]))
    return dict(schema="daedalus.delay_resolution.v1", prior_sha256=PRIOR, plant_hz=384,
                controller_hz=96, score_hz=48, delay_s=1/96, path_sha256=prior["path_sha256"], cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
