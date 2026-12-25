import hashlib
import json

from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_teacher_full_prefix as study


def test_exact_controls_static_reselection_and_preparation():
    result=json.loads(study.ARCHIVE.read_bytes())
    for f,sha in result["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/f).read_bytes()).hexdigest()==sha
    earlier=json.loads(study.matched.ARCHIVE.read_bytes())
    assert result["control_second"]==earlier["cases"]["3.5"]["run"]
    assert result["matched_start_second"]==earlier["cases"]["4.0"]["run"]
    p=result["preparation"]
    assert p["properties"]==earlier["cases"]["4.0"]["properties"]
    assert len(p["starts"])==4 and p["selected"]==study.shelf.transfer.wall.parent.seq.roster.seeds.select(p["starts"])
    if p["motion"]:
        assert p["static_path"]["summary"]["sampled_pass"]
        assert p["motion"]["initial"]["q_rad"]==result["folded_start_rad"]
    if p["hold"]:
        for k in ("q_rad","qd_rad_s","reference_q_rad"):
            assert p["motion"]["terminal"][k]==p["hold"]["start"][k]


def test_policy_teacher_and_state_handoffs():
    r=json.loads(study.ARCHIVE.read_bytes())
    wall=study.shelf.transfer.wall
    arm=wall.section_arm(study.prior.source.bc._changed_forearm_length(study.prior.source.bc.build_arm(),-.02),(40,80,4))
    active=r["preparation"]["released"]
    state=r["preparation"]["hold"]["terminal"] if active else None
    for site in r["sites"]:
        if not active:
            assert site["status"]=="blocked" and site["request"] is None and site["run"] is None
            continue
        assert site["request"]["tool_xyz"]==forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        source,cmd=study.supervisor.choose(site["decision"],site["goal_m"])
        assert source==site["command_source"] and cmd==site["command_m"]
        if site["run"]:
            for k in ("q_rad","qd_rad_s","reference_q_rad"):
                assert state[k]==site["run"]["start"][k]
            if site["hold"]:
                for k in ("q_rad","qd_rad_s","reference_q_rad"):
                    assert site["hold"]["trace"][0][k]==site["run"]["terminal"][k]
                state=site["hold"]["trace"][-1]
        active=site["status"]=="passed"
    assert r["sequence_pass"]==all(s["status"]=="passed" for s in r["sites"])


def test_failed_preparation_blocks_every_request(monkeypatch):
    monkeypatch.setattr(study.retime.physics.schedule,"stock_evaluator",lambda arm:None)
    def forbidden(*args):
        raise AssertionError("Blocked policy dispatch")
    monkeypatch.setattr(study.prior,"dispatch",forbidden)
    rows=study.sites(None,None,[[0,0,0]]*2,{"released":False},{})
    assert [r["status"] for r in rows]==["blocked","blocked"]
