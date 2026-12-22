import copy
import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_cartesian_feedforward_blend as study


def archive():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-cartesian-feedforward-blend-v1.json"
    return json.loads(path.read_bytes())


def test_blend_matches_endpoints_and_quadrature_across_knot():
    from scipy.integrate import quad_vec
    dt, start, end = .103, .10, .125
    knots = [np.array(q) for q in ([.1,.4], [.3,-.2], [0.,.5])]
    def ref(t):
        k = min(int(t/dt),1)
        return study.base.retime.policy.segments.quintic(knots[k], knots[k+1], (t-k*dt)/dt, dt)
    h = end-start
    for alpha in study.ALPHAS:
        got = study.acceleration(alpha, knots, dt, start, end, ref(start)[1])
        # Velocity and position have different kernels for the reference acceleration.
        expected,_ = quad_vec(lambda t: ((1-alpha)/h + 2*alpha*(end-t)/h**2)*ref(t)[2],
                              start,end,points=[dt])
        np.testing.assert_allclose(got,expected,atol=1e-10)


def test_roster_frozen_endpoints_and_numerical_outcomes():
    report = archive()
    load = study.base.retime.policy.segments.load
    pos, vel = load(*study.POSITION_SOURCE), load(*study.VELOCITY_SOURCE)
    assert report["summary"] == study.summarize(report["cases"])
    scores = report["summary"]["scores"]
    assert report["summary"]["minimizing_alphas"] == [.5]
    assert [r["both_deadlines_pass"] for r in scores] == [0, 0, 0, 12, 6]
    assert [1000*r["worst_observed_m"] for r in scores] == pytest.approx(
        [1.864799, 1.528656, 1.256031, 1.309896, 1.859352], abs=1e-6)
    assert report["source_sha256"] == dict((study.POSITION_SOURCE,study.VELOCITY_SOURCE,study.base.retime.SOURCE))
    for case,p,v in zip(report["cases"],pos["cases"],vel["cases"],strict=True):
        for k in ("segment_s","design_sha256","reference_sha256","policy","record_id","task_id"):
            assert case[k] == p[k] == v[k]
        for run in case["runs"]:
            if run["alpha"] == 1:
                control, = (r for r in p["runs"] if (r["plant_hz"],r["phase"]) == (run["plant_hz"],run["phase"]))
                control = {k:v for k,v in control.items() if k not in ("phase","control_sha256")}
            elif run["alpha"] == 0 and run["phase"] == 0:
                control, = (r["average_acceleration_run"] for r in v["pairs"]
                            if r["average_acceleration_run"]["plant_hz"] == run["plant_hz"])
            else:
                assert run["origin"] == "replayed"
                continue
            assert run["run_sha256"] == study.base.retime.policy.learned.bc._digest(control)
            assert run["sites"] == control["sites"]
    removed = copy.deepcopy(report["cases"])
    removed[0]["runs"].pop()
    with pytest.raises(ValueError,match="roster"):
        study.summarize(removed)
    failed = copy.deepcopy(report["cases"])
    for case in failed:
        for run in case["runs"]:
            run["failure"] = {"status":"travel_failure"}
            run["sites"][-1]["error_m"] = None
            run["passes_all"] = False
    assert study.summarize(failed)["minimizing_alphas"] == []


def test_minimax_retains_tied_weights():
    cases = []
    for delta in (-.02, .02):
        for policy in ("teacher", "clone"):
            runs = []
            for alpha in study.ALPHAS:
                for phase in study.clock.PHASES:
                    for hz in (400,800):
                        error = .0008 if alpha in (.25,.75) else .0011
                        sites = [dict(site=i,error_m=error) for i in range(3)]
                        runs.append(dict(alpha=alpha,phase=phase,plant_hz=hz,sites=sites,
                                         passes_all=error<=.001,failure=None))
            cases.append(dict(forearm_delta_m=delta,policy=policy,record_id=str(delta),runs=runs))
    assert study.summarize(cases)["minimizing_alphas"] == [.25,.75]
