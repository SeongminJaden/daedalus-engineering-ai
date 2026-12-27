import math
import pytest
from projects.manipulator import embodiment_grating_mount_bars as study


def test_axis_force_reversal_and_inertia():
    push = study.beam(.155,[1.,-2.,3.],1)
    pull = study.beam(.155,[-1.,2.,-3.],1)
    assert push["compressive_load_bound_n"]-pull["compressive_load_bound_n"] == pytest.approx(2.)
    assert push["stress_bound_pa"] == pull["stress_bound_pa"]
    assert push["root_spring_moment_nm"] == pytest.approx(.155*math.sqrt(10))
    assert push["bar_mass_kg"] == pytest.approx(.155*.004**2*2700)


def test_pose_lineage_and_mass_allocation():
    r = study.audit()
    src = study.io.pinned(study.SOURCE)
    for c,old in zip(r["rows"],src["rows"],strict=True):
        for s,o in zip(c["samples"],old["samples"],strict=True):
            assert s["tick"]==o["tick"]
            for name,b in s["bars"].items():
                assert math.dist(b["root_local_m"],b["tip_local_m"]) == pytest.approx(o["attachment"][name]["pin_center_to_material_m"])
                assert math.hypot(*b["tip_force_local_n"]) == pytest.approx(o["spring_tension_n"])
    assert r["remaining_mass_for_fittings_kg"] == pytest.approx(src["remaining_mass_for_ends_and_mounts_kg"]-sum(r["bar_masses_kg"].values()))
    assert r["installed_qualification"] is None
