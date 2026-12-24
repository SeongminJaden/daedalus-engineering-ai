import hashlib
import json

import pytest
from projects.manipulator import embodiment_panel_tracking_beam as audit


def test_pair_requires_both_complete_passes():
    assert audit.paired_status([{"status": "pass"}] * 2) == "pass"
    assert audit.paired_status([{"status": "pass"}, {"status": "fail"}]) == "fail"
    assert audit.paired_status([None, None]) == "unassessed"
    assert audit.paired_status([{"status": "pass"}]) == "unassessed"


def test_untrusted_source_rejected_before_replay(tmp_path):
    source = tmp_path / "parent.json"
    source.write_text("{}")
    with pytest.raises(ValueError, match="hash"):
        audit.study(source)


def test_corner_pairing_and_absent_paths(tmp_path, monkeypatch):
    arm = audit.structure.design._changed_forearm_length(audit.structure.design.build_arm(), 0.)
    sites = audit.panel.stations()
    assert [sites[i]["goal_m"] for i in audit.CORNERS] == [[.5,.135,-.02],[.5,.135,.02]]
    seed = [0., -.5, 1., 0., -.5, 0.]
    rows = [dict(goal_m=s["goal_m"], motion=None, source_row_id=str(i), request_sha256=str(i),
                 source_status="abstained") for i, s in enumerate(sites)]
    option = dict(group="independent_panel", anchor="prepared", design="nominal", method="frozen",
                  design_sha256=audit.structure.design._digest(arm.model_dump(mode="json")), rows=rows)
    teacher = dict(option, method="teacher", rows=[dict(r, motion={"seed_q_rad":seed},
                                                       source_status="converged") for r in rows])
    src = dict.fromkeys(("policy_source_sha256","adapter_sha256","checkpoint_sha256","split"))
    src.update(duration_s=.25, options=[option,teacher], limits=dict(max_error_m=.001,
               peak_root_stress_pa=1e5,peak_tip_displacement_m=.5e-6))
    path = tmp_path / "source"
    path.write_text(json.dumps(src))
    monkeypatch.setattr(audit.tracking, "SOURCE_SHA", hashlib.sha256(path.read_bytes()).hexdigest())
    calls = []
    def replay(arm, motion, goal, cap):
        calls.append((motion["seed_q_rad"], goal, cap))
        return {"goal": goal}
    monkeypatch.setattr(audit.tracking, "replay", replay)
    monkeypatch.setattr(audit.structure, "evaluate", lambda *args: {"status":"pass"})
    frozen, teacher = audit.study(path)["options"]
    assert [c["runs"] for c in frozen["cases"]] == [None,None]
    assert [v["both_corners"] for v in frozen["verdicts"]] == ["unassessed"] * 2
    assert [v["both_corners"] for v in teacher["verdicts"]] == ["pass"] * 2
    assert calls == [(seed,sites[i]["goal_m"],cap) for i in (0,1) for cap in (4.,3.)]
