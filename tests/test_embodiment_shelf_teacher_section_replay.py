import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_teacher_section_replay as study


def test_baseline_and_held_command_parity():
    r=json.loads(study.ARCHIVE.read_bytes())
    parent=json.loads(study.screen.source.ARCHIVE.read_bytes())
    for f,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/f).read_bytes()).hexdigest()==sha
    a,b=[r["cases"][k]["run"] for k in ("3.5","4.0")]
    assert a==parent["second"]["run"] and a["references_sha256"]==b["references_sha256"]
    assert a["start_tick"]==b["start_tick"]==104 and a["deadline_s"]==b["deadline_s"]==3.75
    assert a["trace_sha256"]!=b["trace_sha256"] and r["revised_prior_route"] is None
    for f in ("q_rad","qd_rad_s","reference_q_rad"):
        assert a["start"][f]==b["start"][f]==parent["hold"]["trace"][-1][f]
    assert parent["second"]["ik"]==r["ik"] and r["decision"]["command_m"] is None


def test_revised_closed_loop_command_and_end_pose():
    r=json.loads(study.ARCHIVE.read_bytes())
    for g,c in r["cases"].items():
        s=study.screen
        arm=s.sections.wall.section_arm(s.prior.source.bc._changed_forearm_length(s.prior.source.bc.build_arm(),-.02),(40,80,float(g)))
        assert s.sections.wall.properties(arm)==c["properties"]
        run=c["run"]
        q,v,ref=[np.array(run["start"][k]) for k in ("q_rad","qd_rad_s","reference_q_rad")]
        tau=s.physics.loaded.payload.torque(arm,q,v,r["kp"]*(ref-q)-r["kd"]*v,r["payload_kg"])
        np.testing.assert_allclose(tau,run["start"]["command"]["requested_nm"],rtol=0,atol=1e-12)
        tcp=forward_kinematics(arm,run["terminal"]["q_rad"]).tool_position()
        assert run["metrics"]["error_m"]==pytest.approx(math.dist(tcp,r["goal_m"]))
        assert c["leg_pass"]==all(run["checks"].values())
