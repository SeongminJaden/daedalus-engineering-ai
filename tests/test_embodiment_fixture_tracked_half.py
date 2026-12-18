import json
import pytest

from projects.manipulator import embodiment_fixture_tracked_half as study
from projects.manipulator.embodiment_fixture_load import ROOT


def test_half_step_identity_and_exact_prehold_history():
    task, role, phase = study.CELL
    common = dict(task_id=task, role=role, velocity_phase=phase, physical_payload_kg=.55,
                  design_sha256="design", task_sha256="task")
    states = [dict(time_s=i/192, tick=i, velocity_rad_s=[0], q_rad=[0], applied_nm=[0]) for i in range(768)]
    blend = dict(**common, protocol="blended", states=states)
    late = dict(**common, protocol="late_only", states=[r.copy() for r in states])
    late["states"][384]["applied_nm"] = [1]
    assert len(study.compare(blend, late)) == 64
    late["states"][383]["applied_nm"] = [1]
    with pytest.raises(ValueError, match="Pre-update"):
        study.compare(blend, late)
    late["velocity_phase"] = 0
    with pytest.raises(ValueError, match="cell"):
        study.compare(blend, late)


def test_saved_peaks_and_rigid_endpoints_match_model_and_control():
    result = json.loads((ROOT/"embodiment-fixture-tracked-half-v1.json").read_bytes())
    b, r = (result["cases"][k] for k in ("blend","replacement"))
    assert r["archive_replay_exact"] and b["archive_replay_exact"]
    assert r["trace_sha256"] != b["trace_sha256"]
    assert r["peak_by_period"]["transfer"] == b["peak_by_period"]["transfer"]
    for metric in ("absolute_root_normal_pa","tool_bend_m"):
        for cell in (b, r):
            peak = cell["peak_by_period"]["hold"][metric]
            field = "signed_root_normal_pa" if metric == "absolute_root_normal_pa" else metric
            assert peak["value"] == abs(peak["witness"][field])
        assert result["replacement_minus_blend"][metric] == (
            r["peak_by_period"]["hold"][metric]["value"]-b["peak_by_period"]["hold"][metric]["value"])
    prior = study.frozen("embodiment-fixture-blend-matrix-v1.json", study.MATRIX_SHA)
    row, = (v for v in prior["cases"] if (v["task_id"],v["role"],v["velocity_phase"]) == study.CELL)
    assert b["rigid_at_4s"] == row["blended"]["at_4s"]
    assert r["rigid_at_4s"] == row["late_only"]["at_4s"]
    assert result["opposite_effect_sign"]["position_norm_m"]
