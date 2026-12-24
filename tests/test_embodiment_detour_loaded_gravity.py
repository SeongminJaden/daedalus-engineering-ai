import hashlib
import json

import numpy as np
import pytest
from core.assembly import gravity_vector, joint_torques
from projects.manipulator import embodiment_detour_loaded_gravity as study

ARCHIVE = study.SOURCE.with_name("embodiment-detour-loaded-gravity-v1.json")


def test_source_pose_and_dynamic_witness_roster():
    raw = study.SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==study.SHA
    source, result = json.loads(raw),json.loads(ARCHIVE.read_bytes())
    assert source["payload_kg"] == result["payloads_kg"][1] == .125
    rows = result["rows"]
    assert [r["tick"] for r in rows]==list(range(149))
    for stage in source["stages"]:
        offset = round(stage["start_s"]*32)
        for i,r in enumerate(stage["run"]["trace"]):
            assert rows[offset+i]["q_rad"]==r["q_rad"]
            assert [stage["stage"],i] in rows[offset+i]["source_rows"]
        for w in stage["beam"]["samples"]:
            tick = offset+w["tick"]
            a, = [s for s in rows[tick]["dynamic"] if s["side"]==w["side"] and s["stage"]==stage["stage"]]
            assert a["stress_pa"]==w["stress_pa"] and a["displacement_m"]==w["displacement_m"]
            cmd = stage["run"]["trace"][a["command_tick"]-offset]["command"]
            assert all(a[k]==cmd[k] for k in ("applied_nm","requested_nm"))
    assert sum(len(r["dynamic"]) for r in rows)==296


def test_independent_gravity_and_beam_witnesses():
    r = json.loads(ARCHIVE.read_bytes())
    arm = study.loaded.assembly()
    for k in study.KEYS:
        tick = r["summary"]["loaded"][k]["tick"]
        row = r["rows"][tick]
        q = np.asarray(row["q_rad"])
        for mode,mass in zip(("empty","loaded"),r["payloads_kg"]):
            torque = joint_torques(arm,q,2700.,tip_force_n=mass*gravity_vector())
            np.testing.assert_allclose(torque,row[mode]["holding_nm"],atol=1e-10)
            assert max(abs(torque))==pytest.approx(row[mode]["torque_nm"],abs=1e-10)
            assert row[mode]["elbow_residual_nm"] < 1e-8
        assert row["loaded"][k]==r["summary"]["loaded"][k]["maximum"]


def test_regenerates_without_rollout(monkeypatch):
    def forbid(*args,**kwargs):
        raise AssertionError("Unexpected simulation")
    monkeypatch.setattr(study.loaded,"phase",forbid)
    monkeypatch.setattr(study.loaded.replay.SCHEDULE.servo,"midpoint_step",forbid)
    data = study.audit()
    assert json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n"==ARCHIVE.read_text()
