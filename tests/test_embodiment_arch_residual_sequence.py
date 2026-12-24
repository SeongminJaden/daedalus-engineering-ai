import copy
import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_residual_sequence as study


def test_first_leg_parity_and_actual_feedback():
    r=json.loads(study.ARCHIVE.read_bytes())
    for name,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==sha
    src=json.loads(study.roster.ARCHIVE.read_bytes())
    prior=study.prior
    arm=prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),-.02)
    model=json.loads(prior.source.ARCHIVE.read_bytes())["model"]
    for name,branch in r["branches"].items():
        rows=branch["rows"]
        study.verify(rows,src["first_leg_only"][name][0],r["task"]["xyz_m"])
        q=r["initial_q_rad"]
        for row in rows:
            if row["request"] is None:
                assert row["status"]=="blocked_by_predecessor" and row["run"] is None
                continue
            tcp=forward_kinematics(arm,q).tool_position()
            np.testing.assert_array_equal(tcp,row["request"]["tool_xyz"])
            if row["run"] is not None:
                run=row["run"]
                assert run["start"]["q_rad"]==q and run["pair_count"]==170
                if name=="adapted":
                    expected=tcp+np.subtract(row["goal_m"],tcp)@np.array(model["weights"])
                    np.testing.assert_array_equal(expected,row["decision"]["command_m"])
                q=run["final"]["q_rad"]
                tip=forward_kinematics(arm,q).tool_position()
                assert math.dist(tip,row["goal_m"])==pytest.approx(run["metrics"]["error_m"])
        assert branch["sequence_pass"]==all(s["status"]=="passed" for s in rows)


def test_refuse_reset_and_blocked_successor():
    r=json.loads(study.ARCHIVE.read_bytes())
    p=r["task"]["xyz_m"]
    baseline=copy.deepcopy(r["branches"]["baseline"]["rows"])
    baseline[1]["request"]={}
    with pytest.raises(ValueError,match="after rejection"):
        study.verify(baseline,baseline[0],p)
    adapted=copy.deepcopy(r["branches"]["adapted"]["rows"])
    assert adapted[1]["run"]
    adapted[1]["run"]["start"]["qd_rad_s"]=[0.]*6
    with pytest.raises(ValueError,match="Handoff"):
        study.verify(adapted,adapted[0],p)
