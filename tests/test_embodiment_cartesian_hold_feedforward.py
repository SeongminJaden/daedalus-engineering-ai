import json
from pathlib import Path

import numpy as np
from scipy.integrate import quad_vec

from projects.manipulator import embodiment_cartesian_hold_feedforward as study


def test_average_reference_acceleration_matches_quadrature_across_knot_and_partial_hold():
    knots = np.array([[0.,0.],[1.,-.5],[-.5,.25]])
    dt = .103
    def reference(t):
        i = int(t>dt)
        return study.base.retime.policy.segments.quintic(knots[i],knots[i+1],(t-i*dt)/dt,dt)
    for start,end in [(0,.025),(.1,.125),(.2,2*dt)]:
        mean = study.average_acceleration(knots,dt,start,end,reference(start)[1])
        integral, _ = quad_vec(lambda t:reference(t)[2], start,end,points=[dt] if start<dt<end else [])
        np.testing.assert_allclose((end-start)*mean, integral, atol=1e-12)


def test_archive_is_paired_at_the_exact_same_states_and_clock():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-hold-feedforward-v1.json"
    report = json.loads(path.read_bytes())
    baseline = study.base.retime.policy.segments.load(*study.SOURCE)
    assert len(report["cases"]) == 4
    for c,old in zip(report["cases"],baseline["cases"],strict=True):
        control, = [t for t in old["trials"] if t["scale"]==2]
        assert c["segment_s"] == control["segment_s"]
        for pair,prior in zip(c["pairs"],control["runs"],strict=True):
            run = pair["average_acceleration_run"]
            assert pair["baseline_run_sha256"] == study.base.retime.policy.learned.bc._digest(prior)
            assert run["sites"][0] == prior["sites"][0]
            assert run["sites"][0]["tracking_error_m"] == 0
            assert run["plant_hz"] == prior["plant_hz"] and run["failure"] is None
            assert [s["time_s"] for s in run["commands"]] == [s["time_s"] for s in prior["commands"]]
            assert [s["time_s"] for s in run["sites"]] == [s["time_s"] for s in prior["sites"]]
