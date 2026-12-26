"""Measure transfer of empirical torque and beam forecast corrections across two sections."""
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_clip_tower_gate_calibration as calibration

io = calibration.io
RAIL = ("embodiment-guide-rail-section-schedule-v1.json", "ff3484825a0c6e80daf17fab60104bfc3fcf1da24b59e08e19e3596f0c3d75e5")
PRIOR = ("embodiment-clip-tower-gate-calibration-v1.json", "de1d248dc6584c92daef1824f4efedcc1b405b9aa8855b4d6211c6011e04a224")
SECTIONS = calibration.study.SECTIONS


def calibration_jogs(donor, prep):
    sim = calibration.sim
    bc, geo = sim.source.radial.bc, sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), tuple(donor["section_mm"]))
    if (geo.properties(arm) != donor["properties"] or donor["limits"] != prep["limits"]
            or donor["payload_kg"] != calibration.gate.dynamics.loaded.MASS or donor["rates_hz"] != [32, 256]):
        raise ValueError("Calibration mechanism or clock mismatch")
    state = donor["release"]
    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    start = forward_kinematics(arm, state["q_rad"]).tool_position()
    rows = []
    for axis, delta in enumerate(np.eye(3) * calibration.TRAIN["jog_m"]):
        ticks = calibration.TRAIN["ticks"]
        goal = (start + delta).tolist()
        ik = bc.solve_position(arm, goal, state["q_rad"], .0001, [4.] * 6, 70, 2700.)
        forecast = run = None
        if ik["position_status"] == "reached" and ik["within_joint_limits"]:
            end = ik["retarget_q_rad"]
            forecast = calibration.gate.predict(arm, state, end, donor, ticks)
            run = calibration.gate.dynamics.movement(arm, stock, state, end, goal, ticks,
                                                     donor["identity"]["inertia_kg_m2"], prep)
            if any(run["trace"][0][k] != v for k, v in state.items()):
                raise ValueError("Changed calibration start")
        rows.append(dict(axis=axis, split=calibration.TRAIN["split"], ticks=ticks, goal_m=goal,
                         delta_m=delta.tolist(), ik=ik, forecast=forecast, run=run))
    return rows


def assess(mark, models):
    predictions = {"original": mark["allowed"]}
    margins = {"original": mark["forecast_margins"]}
    for section, model in models.items():
        corrected = (calibration.adjusted({"margins": mark["forecast_margins"]}, model)
                     if model and mark["forecast_margins"] is not None else None)
        predictions[section] = corrected["allow"] if corrected else None
        margins[section] = corrected["margins"] if corrected else None
    return dict(mark, predictions=predictions, margins=margins, labels={
        k: calibration.gate.classify(v, mark["passed"]) if v is not None and mark["passed"] is not None else "unscored"
        for k, v in predictions.items()})


def audit():
    source, dev = calibration.source, calibration.dev
    prior, aspect, nominal, prep = map(io.pinned, (PRIOR, dev.ASPECT, source.NOMINAL, source.parent.PREP))
    if calibration.fit(prior["training"]) != prior["model"] or prior["protocol"]["design"] != nominal["identity"]:
        raise ValueError("Unverified donor calibration")
    training = calibration_jogs(aspect, prep)
    models = dict(zip(SECTIONS, (prior["model"], calibration.fit(training)), strict=True))
    rail = io.pinned(RAIL)
    trials = {}
    for section, donor in zip(SECTIONS, (nominal, aspect), strict=True):
        identity = dict(identity=donor["identity"], release_sha256=io.digest(donor["release"]))
        if rail["designs"][section] != identity or donor["caps"] != rail["caps"]:
            raise ValueError("Design, release or limits differ")
        option, = [o for o in rail["options"] if o["section"] == section and o["ticks"] == calibration.TRAIN["ticks"]]
        if [r["goal_m"] for r in option["marks"]] != rail["goals_m"]:
            raise ValueError("Incomplete ordered comparison")
        trials[section] = [assess(mark, models) for mark in option["marks"]]
    return dict(schema="daedalus.aspect_gate_calibration.v1", sources=dict([PRIOR, RAIL, dev.ASPECT, source.NOMINAL, source.parent.PREP]),
                models=models, designs=rail["designs"], caps=rail["caps"], payload_kg=rail["payload_kg"],
                rates_hz=aspect["rates_hz"], policy_sha256=rail["model_sha256"], training=training, trials=trials,
                scope="Three calibration jogs per arm; retrospective scoring on two reused guide-rail marks per arm. Empirical offsets.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
