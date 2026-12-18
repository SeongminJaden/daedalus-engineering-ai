import json
import numpy as np
import pytest

from projects.manipulator import embodiment_fixture_switch_load as study


def test_switch_witnesses_use_distinct_commands_at_same_state():
    report=json.loads((study.ROOT/"embodiment-fixture-switch-load-v1.json").read_bytes())
    trace=study.frozen("embodiment-fixture-tracked-load-v1.json",study.CANDIDATE_SHA)["states"]
    assert report["right_hand_sites_matched"] == 383
    for period,peaks in report["peak_absolute_jumps"].items():
        for metric,p in peaks.items():
            i=p["tick"]
            assert 0<i<768 and i%2==0 and (i<384)==(period=="transfer")
            assert p["q_rad"]==trace[i]["q_rad"] and p["velocity_rad_s"]==trace[i]["velocity_rad_s"]
            l,r=p["left"],p["right"]
            assert l["applied_nm"]==trace[i-1]["applied_nm"] and r["applied_nm"]==trace[i]["applied_nm"]
            assert all(r[k]==trace[i][k] for k in r)
            values = dict(max_joint_accel_jump_rad_s2=max(abs(a-b) for a,b in zip(l["acceleration_rad_s2"],r["acceleration_rad_s2"])),
                          absolute_peak_stress_jump_pa=abs(abs(l["signed_root_normal_pa"])-abs(r["signed_root_normal_pa"])),
                          tool_bend_norm_jump_m=abs(l["tool_bend_m"]-r["tool_bend_m"]),
                          tool_bend_vector_jump_m=np.linalg.norm(np.subtract(l["tool_bend_base_m"],r["tool_bend_base_m"])))
            assert p["value"]==pytest.approx(values[metric],rel=1e-14,abs=0)
