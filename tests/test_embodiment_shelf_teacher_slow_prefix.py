import hashlib
import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_teacher_slow_prefix as study


def test_baseline_identity_and_single_clock_change():
    report=json.loads(study.ARCHIVE.read_bytes())
    parent=json.loads(study.source.ARCHIVE.read_bytes())
    for f,sha in report["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/f).read_bytes()).hexdigest()==sha
    baseline=report["baseline"]
    new=report["motion"]
    assert baseline==parent["preparation"]["motion"] and baseline["checks"]["stress_pa"] is False
    assert baseline["initial"]["q_rad"]==new["initial"]["q_rad"]==report["start_q_rad"]
    assert new["initial"]["qd_rad_s"]==[0.]*6 and new["ticks"]==96 and baseline["ticks"]==64
    knots=[report["start_q_rad"],report["end_q_rad"]]
    refs=[dict(time_s=i/32,reference_q_rad=study.source.retime.physics.loaded.reference(knots,[96],i)[0].tolist()) for i in range(97)]
    assert study.source.prior.source.bc._digest(refs)==new["reference_sha256"]
    assert [r["deadline_s"] for r in report["sites"]]==[4.25,4.75]


def test_fk_handoff_and_actual_gate():
    r=json.loads(study.ARCHIVE.read_bytes())
    wall=study.source.shelf.transfer.wall
    arm=wall.section_arm(study.source.prior.source.bc._changed_forearm_length(study.source.prior.source.bc.build_arm(),-.02),(40,80,4))
    motion=r["motion"]
    xyz=forward_kinematics(arm,motion["terminal"]["q_rad"]).tool_position()
    assert motion["terminal"]["task_error_m"]==pytest.approx(math.dist(xyz,r["target_tcp_m"]))
    physical=all(motion["checks"][k] for k in ("deadline","unclipped","travel","stock","stress_pa","displacement_m"))
    assert physical==(r["hold"] is not None)
    if physical:
        for field in ("q_rad","qd_rad_s","reference_q_rad"):
            assert r["hold"]["start"][field]==motion["terminal"][field]
        assert r["hold"]["start_tick"]==96 and r["hold"]["deadline_s"]==3.5
    active=r["released"]
    state=r["hold"]["terminal"] if active else None
    for site in r["sites"]:
        if not active:
            assert site["status"]=="blocked" and site["request"] is None and site["run"] is None
            continue
        assert site["request"]["tool_xyz"]==forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        if site["run"]:
            for field in ("q_rad","qd_rad_s","reference_q_rad"):
                assert site["run"]["start"][field]==state[field]
        if site["hold"]:
            state=site["hold"]["trace"][-1]
        active=site["status"]=="passed"


def test_absolute_labels_shift_without_local_state_shift():
    phase=dict(start_tick=80,deadline_s=3.125,failed_pairs=[dict(tick=82)],terminal=dict(tick=20,time_s=.625))
    rows=[dict(deadline_s=3.25,run=phase,hold=None)]
    study.shift_site_clock(rows)
    assert rows[0]["deadline_s"]==4.25 and phase["start_tick"]==112 and phase["deadline_s"]==4.125
    assert phase["failed_pairs"][0]["tick"]==114 and phase["terminal"]==dict(tick=20,time_s=.625)
