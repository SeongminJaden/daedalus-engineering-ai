import json

import numpy as np
from projects.manipulator import embodiment_arch_base_mid_refinement as study


def test_clock_controls_first_command_and_signed_deltas():
    prev = study.parent.wall.previous
    root = prev.family.bc.ROOT
    report = json.loads((root/"embodiment-arch-base-mid-refinement-v1.json").read_bytes())
    parent = prev.family.base.retime.policy.segments.load(*study.SOURCE)
    base, fine = parent["midpoint_run"],report["refined"]
    assert report["design_sha256"] == base["design_sha256"]
    assert report["calls_sha256"] == parent["calls_sha256"]
    assert [c["time_s"] for c in fine["commands"]] == [i/40 for i in range(12)]
    assert fine["commands"][0] == base["commands"][0]
    for a,b,change in zip(base["sites"],fine["sites"],report["site_error_delta_m"],strict=True):
        assert a["time_s"] == b["time_s"]
        assert b["error_m"]-a["error_m"] == change
        assert b["passes"] == (b["error_m"] <= .001)
    for k,v in report["torque_delta_nm"].items():
        np.testing.assert_allclose(v,np.subtract(fine[k],base[k]),atol=0,rtol=0)


def test_unloaded_grid_solver_matches_original_midpoint_equations():
    prev = study.parent.wall.previous
    parent = prev.family.base.retime.policy.segments.load(*study.SOURCE)
    arm = prev.family.bc._changed_forearm_length(prev.family.bc.build_arm(),.02)
    arm.link("base_column").genome.section.outer_height_m = .13
    q = np.array(parent["initial_q_rad"])
    v = np.linspace(-.3,.2,6)
    tau = np.array(parent["midpoint_run"]["commands"][0]["applied_nm"])
    h = 1/800
    def solve(q,v):
        return prev.dynamics.point.acceleration(arm,q,v,tau,2700.,delta=0.,payload_kg=0.)
    vm = v+.5*h*solve(q,v)
    expected = q+h*vm, v+h*solve(q+.5*h*v,vm)
    actual = study.feedback.fb.midpoint_step(arm,q,v,tau,h)
    np.testing.assert_allclose(actual,expected,atol=1e-12,rtol=0)
