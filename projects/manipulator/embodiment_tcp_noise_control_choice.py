"""Seal a controller choice on seed 8111 and score the reused seed 8117 separately."""
import json
import math

import numpy as np

from . import embodiment_tcp_noise_filter_transfer as study

io = study.io
prior = study.prior
TRANSFER = ("embodiment-tcp-noise-filter-transfer-v1.json",
            "7b42fb0189e67e1fc9b416a0a0050e0d78c28cad324b67f1219c516c0296218e")
MODES = ("control", "filtered")


def decide(rows, seed):
    """Use development evidence only. Minimize peak demand among fully passing modes."""
    if seed != prior.SEED:
        raise ValueError("Development noise seed mismatch")
    eligible, unknown, failed = [], [], []
    for mode in MODES:
        row = rows.get(mode, {})
        checks = row.get("checks", {})
        torque = row.get("peak_requested_nm")
        if (set(checks) != prior.pair.GATES or any(type(v) is not bool for v in checks.values())
                or not isinstance(torque, (int, float)) or not math.isfinite(torque)):
            unknown.append(mode)
        elif all(checks.values()) and row.get("status") == "passed":
            eligible.append((torque, MODES.index(mode), mode))
        elif not all(checks.values()) and row.get("status") == "failed":
            failed.append(mode)
        else:
            raise ValueError("Inconsistent physical outcome")
    return dict(selected=min(eligible)[2] if eligible else None, failed=failed, unknown=unknown,
                seed=seed, evidence_sha256=io.digest(rows))


def development_replay(old):
    arm_source = study.arm_source
    dowel = prior.pair.enc.cam.seq.prior.static.dowel
    prep_ref = prior.pair.enc.cam.seq.prior.replay.source.parent.PREP
    ctrl, cal, prep = map(io.pinned, (arm_source.transfer.AK70, arm_source.CAL, prep_ref))
    state = arm_source.transfer.release(ctrl)
    p, old_plan = ctrl["plan"], old["plan"]
    model = cal["models"]["sensor_scale_xyz"]
    if (io.digest(state) != old_plan["release_sha256"] or p["design"] != old_plan["design"]
            or model["sha256"] != old_plan["adapter_sha256"] or io.digest(model["body"]) != model["sha256"]
            or p["caps"] != old_plan["caps"] or p["payload_kg"] != old_plan["payload_kg"]):
        raise ValueError("Development plant or calibration changed")
    rot, _ = arm_source.adapter.demo.frame(arm_source.adapter.PLAN["evaluation_frame"])
    sensor = dict(rotation=rot, scale=np.asarray(arm_source.adapter.PLAN["sensor_scale_xyz"]),
                  coeff=np.asarray(model["body"]["coefficients"]))
    geo, bc = dowel.sim.source.transfer.wall, dowel.sim.source.radial.bc
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), p["section_mm"])
    if geo.properties(arm) != ctrl["properties"] or p["limits"] != prep["limits"]:
        raise ValueError("Development geometry or limits changed")
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    noise = prior.noise_sequence()
    if io.digest(noise.tolist()) != old_plan["noise_sha256"] or old_plan["sensor_noise"]["seed"] != prior.SEED:
        raise ValueError("Development observations changed")
    run = study.f.movement(arm, stock, state, ctrl["ik"]["retarget_q_rad"], p["goal_m"],
                           p["design"]["inertia_kg_m2"], prep, sensor, "corrected",
                           noise_local_m=noise, mean_two_tcp_errors=True)
    prior.pair.enc.comparison.verify_trace(run, state)
    study.check_filter_trace(run, True)
    if run["checks"]["completed"] and run["source_reference_sha256"] != old_plan["reference_sha256"]:
        raise ValueError("Command reference changed")
    checks = {k: v for k, v in run["checks"].items() if k not in ("terminal_joint", "terminal_speed")}
    checks.update(mass=p["design"]["mass_kg"] <= p["caps"]["mass_kg"],
                  torque_budget=run["peak_requested_nm"] <= p["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"] <= p["caps"]["stress_pa"])
    if set(checks) != prior.pair.GATES:
        raise ValueError("Changed physical gates")
    return arm_source.drive.controls.summarize(run, checks), run


def report():
    old = io.pinned(study.DEVELOPMENT)
    filtered, run = development_replay(old)
    dev = dict(control=old["noisy"], filtered=filtered)
    decision = decide(dev, prior.SEED)
    seal = io.digest(decision)
    held = io.pinned(TRANSFER)
    for key in ("release_sha256", "reference_sha256", "design", "payload_kg", "adapter_sha256", "caps"):
        if old["plan"][key] != held["plan"][key]:
            raise ValueError(f"Changed transfer protocol: {key}")
    if held["plan"]["evaluation_seed"] != study.EVAL_SEED or study.EVAL_SEED == prior.SEED:
        raise ValueError("Noise split changed")
    transfer = {mode: held["cases"][mode]["summary"] for mode in MODES}
    selected = decision["selected"]
    return dict(schema="daedalus.tcp_noise_control_choice.v1", sources=dict((study.DEVELOPMENT, TRANSFER)),
                caps=old["plan"]["caps"], development=dev, development_filtered_run=run,
                decision=decision, decision_sha256=seal, transfer=transfer, transfer_seed=study.EVAL_SEED,
                selected_transfer=transfer[selected] if selected else None,
                scope="Retrospective noise split on one synthetic encoder task and achieved release. "
                      "Full original gate roster. Only the filtered development trajectory is new. "
                      "No fitting, probability estimate or hardware validation.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
