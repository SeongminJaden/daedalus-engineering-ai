import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_cartesian_command_phase as phase


def test_clock_includes_start_and_respects_partial_holds():
    for offset_ms in (0, 10, 20):
        ticks = phase.base.command_times(.11, offset_ms / 25)
        expected = {0, *range(offset_ms, 110, 25)}
        assert ticks == [ms / 1000 for ms in sorted(expected)]
        assert all(t * 400 == pytest.approx(round(t * 400)) for t in ticks)
    assert phase.base.command_times(.01, .4) == [0.]
    for invalid in (-.1, 1., float("nan")):
        with pytest.raises(ValueError):
            phase.base.command_times(.11, invalid)


def test_frozen_control_and_shifted_command_and_deadline_clocks():
    root = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    report = json.loads((root / "embodiment-cartesian-command-phase-v1.json").read_bytes())
    source = phase.base.retime.policy.segments.load(*phase.SOURCE)
    assert report["source_sha256"] == phase.SOURCE[1] and report["split"] == "development"
    assert len(report["cases"]) == 4
    for case, control in zip(report["cases"], source["cases"], strict=True):
        assert case["reference_sha256"] == control["reference_sha256"]
        assert case["design_sha256"] == control["design_sha256"]
        assert {(r["phase"],r["plant_hz"]) for r in case["runs"]} == {
            (f,hz) for f in phase.PHASES for hz in (400,800)}
        for run in case["runs"]:
            original, = (p["position_run"] for p in control["pairs"] if p["position_run"]["plant_hz"] == run["plant_hz"])
            assert run["control_sha256"] == phase.base.retime.policy.learned.bc._digest(original)
            if run["phase"] == 0:
                assert all(run[k] == v for k,v in original.items())
            deadlines = [s["time_s"] for s in original["sites"]]
            assert [s["time_s"] for s in run["sites"]] == deadlines
            assert run["sites"][0] == original["sites"][0]
            assert [c["time_s"] for c in run["commands"]] == phase.base.command_times(deadlines[-1],run["phase"])
            assert run["passes_all"] == all(s["error_m"] <= .001 for s in run["sites"])
            assert run["failure"] is None and run["clipped_commands"] == 0
            if run["phase"]:
                assert run["sites"][1]["passes"] is False
                assert run["sites"][2]["passes"] == (run["phase"] == .8 or case["forearm_delta_m"] > 0)
