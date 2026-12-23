import json
import numpy as np
from projects.manipulator import embodiment_arch_base_dynamic_mid as screen


def test_intermediate_effort_from_signed_held_commands_and_control_clocks():
    prev = screen.prior.wall.previous
    report = json.loads((prev.family.bc.ROOT/"embodiment-arch-base-dynamic-mid-v1.json").read_bytes())
    source = prev.family.base.retime.policy.segments.load(*screen.SOURCE)
    assert report["tested_heights_mm"] == [90.,130.,171.5625]
    mid = report["midpoint_run"]
    t = [c["time_s"] for c in mid["commands"]]
    u = np.asarray([c["applied_nm"][0] for c in mid["commands"]])
    weights = np.diff([*t,mid["sites"][-1]["time_s"]])
    for endpoint in source["runs"]:
        assert t == [c["time_s"] for c in endpoint["commands"]]
    peaks = report["comparisons"]["peak_abs_applied_nm"]
    rms = report["comparisons"]["time_weighted_rms_applied_nm"]
    assert peaks["values"] == [source["runs"][0]["peak_abs_applied_nm"][0], max(abs(u)), source["runs"][1]["peak_abs_applied_nm"][0]]
    np.testing.assert_allclose(rms["values"][1], np.sqrt(sum(weights*u*u)/sum(weights)), rtol=1e-14)
    assert rms["order"] == peaks["order"] == "nondecreasing"
    assert report["deadline_passes"] == [[True,False,True,True]]*3


def test_trends_preserve_reversals_ties_and_missing_outcomes():
    assert screen.trend([1.,2.,1.]) == "nonmonotonic"
    assert screen.trend([1.,1.,1.]) == "constant"
    assert screen.trend([2.,2.,1.]) == "nonincreasing"
    assert screen.trend([1.,None,1.]) == "unassessed"
