from pathlib import Path

import pytest

from projects.manipulator.arm import build_arm
from projects.manipulator.embodiment_structure import forearm_screen,structure_rows


def test_nominal_uniform_tube_replay():
    arm = build_arm()
    result = forearm_screen(arm,100,1e6,5e-6)
    h,b,t,L = .07,.05,.004,arm.link("forearm").length_m
    inertia = (b*h**3-(b-2*t)*(h-2*t)**3)/12
    assert result["root_bending_stress_pa"]==pytest.approx(100*L*h/(2*inertia))
    assert result["tip_bending_m"]==pytest.approx(100*L**3/(3*70e9*inertia))
    assert result["tip_shear_m"]==pytest.approx(100*L/(25.735294117647e9*2*t*h),rel=.001)
    assert forearm_screen(arm,0,1,1e-12)["passes"]
    with pytest.raises(ValueError):
        forearm_screen(arm,-1,1,1)


def test_join_preserves_tracking_and_structure_failures():
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    rows = list(structure_rows(data/"embodiment-policy-v1.json",data/"embodiment-return-v1.json"))
    assert [r["combined_pass"] for r in rows]==[True,False,False,True,True,False]
    assert rows[1]["forearm_structure"]["passes"] and not rows[1]["settling"]["settled"]
    assert rows[-1]["settling"]["settled_and_sampled_torque_pass"] and not rows[-1]["forearm_structure"]["passes"]
    for row in rows:
        base = row["forearm_structure"]
        thin = row["thin_wall_static_only"]
        assert thin["design_sha256"]!=row["settling"]["design_sha256"]
        assert thin["structure"]["length_m"]==base["length_m"]
        assert thin["structure"]["tip_shear_m"]==pytest.approx(2*base["tip_shear_m"])
        assert thin["structure"]["root_bending_stress_pa"]>base["root_bending_stress_pa"]
        assert not thin["structure"]["passes"]
