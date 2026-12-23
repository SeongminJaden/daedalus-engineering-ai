import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_nullspace_rotation as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-nullspace-rotation-v1.json"


def test_roster_replay_and_call_guard(monkeypatch):
    called = []
    infer = study.support.clone.infer
    def counted(request):
        called.append(request["request_sha256"])
        return infer(request)
    monkeypatch.setattr(study.support.clone, "infer", counted)
    result = study.study()
    assert ARCHIVE.read_bytes() == (json.dumps(result,indent=2,allow_nan=False)+"\n").encode()
    sites = [s for p in result["pairs"] for s in p["sites"]]
    assert len(sites) == 20 and len(called) == 4
    assert called == [s["request_sha256"] for s in sites if s["status"] == "evaluated"]
    assert all(s["response_sha256"] is None and s["comparison"] is None for s in sites if s["status"] == "abstained")


def test_independent_fk_and_matched_probes():
    a = json.loads(ARCHIVE.read_text())
    src = study.support.grid.fixed.load(*study.MAP)
    for p in a["pairs"]:
        original, = (r for r in src["cases"] if r["design_sha256"] == p["design_sha256"])
        arm = study.support.clone.bc._changed_forearm_length(study.support.clone.bc.build_arm(),p["forearm_change_m"])
        arm.tool_offset_m += a["tcp_extension_m"]
        assert [s["name"] for s in p["sites"] if s["comparison"]] == ["x+0_z+6","x+6_z+0"]
        for s, source in zip(p["sites"],original["sites"],strict=True):
            if s["comparison"] is None:
                continue
            c = s["comparison"]
            assert c["status"] == "applied" and c["position_rank"] == c["angular_rank_in_nullspace"] == 3
            assert c["secondary"]["total_joint_step_rad"] <= .2 and c["command_residual_change_m"] > 0
            initial = forward_kinematics(arm,source["increment"]["q_before_rad"]).tool
            for k in ("primary","secondary"):
                q = c[k]["q_rad"]
                assert arm.within_limits(q,tol=0.)
                final = forward_kinematics(arm,q).tool
                np.testing.assert_allclose(np.cos(c[k]["actual_rotation_rad"]),
                                           (np.trace(initial[:3,:3].T @ final[:3,:3])-1)/2,atol=1e-14,rtol=0)
                np.testing.assert_allclose(c[k]["cartesian_command_residual_m"],
                                           np.linalg.norm(final[:3,3]-source["response"]["command_target_xyz_m"]),atol=1e-15,rtol=0)
