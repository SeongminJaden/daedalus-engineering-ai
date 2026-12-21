import json
import math

import pytest

from projects.manipulator import embodiment_behavior_clone_wall as m


def test_mass_stiffness_and_signed_vectors():
    doc=m.study()
    archive=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-wall-v1.json").read_text())
    assert doc==archive and len(doc["sections"])==6
    assert len({(r["task_id"],r["variant_sha256"],r["policy"]) for r in doc["rows"]})==24
    for sec in doc["sections"].values():
        t=sec["wall_mm"]/1000
        w,h=.05,.07
        iw,ih=w-2*t,h-2*t
        area=w*h-iw*ih
        assert sec["area_m2"]==pytest.approx(area)
        assert sec["forearm_mass_kg"]==pytest.approx(2700*area*sec["length_m"])
        assert sorted(sec["second_moments_m4"])==pytest.approx(sorted([(w*h**3-iw*ih**3)/12,(h*w**3-ih*iw**3)/12]))
        assert sec["forearm_weight_base_n"]==pytest.approx([f*sec["forearm_mass_kg"] for f in doc["gravity_base_m_s2"]])
    for row in doc["rows"]:
        assert row["corrected_error_m"]==pytest.approx(math.hypot(*[u+v for u,v in zip(row["rigid_residual_base_m"],row["gravity_shift_base_m"])]))


def test_exact_baseline_reproduction_and_fixed_state():
    archive=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-wall-v1.json").read_text())
    original=m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    for old in original["rows"]:
        group=[r for r in archive["rows"] if (r["source"],r["policy"])==(old["source"],old["policy"])]
        assert [r["wall_mm"] for r in group]==[2,3,4]
        assert all(r["final_q_rad"]==old["final_q_rad"] for r in group)
        assert group[-1]["gravity_shift_base_m"]==old["gravity_shift_base_m"]
        assert group[-1]["extreme_root_normal_stress_pa"]==old["extreme_root_normal_stress_pa"]
