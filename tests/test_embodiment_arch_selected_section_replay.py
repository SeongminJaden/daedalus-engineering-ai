import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_selected_section_replay as study


def test_run_identity_and_handoff():
    result=json.loads(study.ARCHIVE.read_bytes())
    for name,sha in result["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==sha
    control=json.loads(study.wall.parent.ARCHIVE.read_bytes())
    prep=json.loads(study.rest.ARCHIVE.read_bytes())
    for name,case in result["cases"].items():
        old=control["cases"][name]["rows"]
        assert case["original_rows_sha256"]==study.wall.parent.bc._digest(old)
        assert case["properties"]["design_sha256"]==prep["cases"][name]["design_sha256"]["40x80x3.5"]
        assert case["rows"][0]["request"]==old[0]["request"] and case["rows"][0]["decision"]==old[0]["decision"]
        assert case["initial_q_rad"]==prep["cases"][name]["policy_start_q_rad"]
        study.wall.parent.seq.verify(case["rows"],case["rows"][0],result["task"]["xyz_m"])
        assert case["sequence_pass"]==all(r["status"]=="passed" for r in case["rows"])


def test_revised_dynamics_at_initial_command_and_final_fk():
    result=json.loads(study.ARCHIVE.read_bytes())
    for name,case in result["cases"].items():
        arm=study.wall.section_arm(study.wall.parent.bc._changed_forearm_length(
            study.wall.parent.bc.build_arm(),-.02 if name=="short" else 0.),(40,80,3.5))
        assert study.wall.properties(arm)==case["properties"]
        run=case["rows"][0]["run"]
        # Rest-to-rest quintic at time zero has zero speed and acceleration.
        q=np.array(case["initial_q_rad"])
        zero=np.zeros(6)
        torque=study.prior.physics.loaded.payload.torque(arm,q,zero,zero,result["payload_kg"])
        np.testing.assert_allclose(torque,run["start"]["command"]["requested_nm"],atol=1e-12,rtol=0)
        for row in case["rows"]:
            if row["run"] is None:
                continue
            run=row["run"]
            tcp=forward_kinematics(arm,run["final"]["q_rad"]).tool_position()
            assert math.dist(tcp,row["goal_m"])==pytest.approx(run["metrics"]["error_m"],abs=1e-12)
            assert run["pair_count"]==10*(run["final"]["tick"]+1)
