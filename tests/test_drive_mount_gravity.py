import math

import pytest

from projects.manipulator.arm import build_arm
from projects.manipulator.drive_mount_gravity import drive_mount_gravity


def study_inputs():
    joints=build_arm().actuated_joints()
    rows=[dict(axis=j.name,drive=f"drive {i}",quantity=1,layout="test",length_change_m=.004,
               outer_height_m=.0815,outer_width_m=.0425,nominal_wall_m=.006) for i,j in enumerate(joints)]
    loads={row["axis"]:dict(drive=row["drive"],mass_kg=0.) for row in rows}
    return rows,{"axes":loads},[j.name for j in joints]


def test_parent_mounted_drive_loads_only_upstream_axes_including_massless_arm_control():
    rows,masses,names=study_inputs()
    extended={"extended":[0.]*6}
    zero=drive_mount_gravity(rows,masses,extended)
    assert not any(zero["poses"]["extended"]["holding_increment_nm"].values())
    masses["axes"][names[0]].update(mass_kg=5.,offset_parent_m=[.5,.1,.2])
    masses["axes"][names[2]].update(mass_kg=2.,offset_parent_m=[.03,0.,0.])
    masses["axes"][names[3]]["mass_kg"]=1.
    out=drive_mount_gravity(rows,masses,extended)
    gravity=9.80665
    upper=build_arm().joint(names[2]).origin_transform()[0,3]
    forearm=build_arm().link("forearm").length_m+.004
    measured=out["poses"]["extended"]["holding_increment_nm"]
    assert measured[names[1]]==pytest.approx(gravity*(2*(upper+.03)+upper+forearm))
    assert measured[names[2]]==pytest.approx(gravity*forearm)
    assert measured[names[0]]==measured[names[3]]==measured[names[4]]==measured[names[5]]==0.
    assert out["fixed_base_drive_mass_kg"]==5. and out["moving_drive_mass_kg"]==3.
    assert not any(out["poses"]["extended"]["drives"][names[0]]["holding_increment_nm"].values())


def test_offset_rotates_with_parent_and_counteracts_gravity():
    rows,masses,names=study_inputs()
    masses["axes"][names[2]].update(mass_kg=2.,offset_parent_m=[0.,.04,0.])
    q=.4
    poses={"tilt":[0.,q,-.1,.3,0.,0.],"flipped":[0.,q,.8,.1,0.,0.]}
    out=drive_mount_gravity(rows,masses,poses)
    length=build_arm().joint(names[2]).origin_transform()[0,3]
    # The derivative of 2*g*(L*sin(q) + .04*cos(q)) is the holding moment.
    expected=2*9.80665*(length*math.cos(q)-.04*math.sin(q))
    assert out["poses"]["tilt"]["holding_increment_nm"][names[1]]==pytest.approx(expected)
    assert out["poses"]["flipped"]["holding_increment_nm"]==out["poses"]["tilt"]["holding_increment_nm"]
    assert out["poses"]["tilt"]["drives"][names[2]]["holding_increment_nm"][names[2]]==0.


def test_reject_mismatched_mass_catalog_invalid_pose_and_mixed_bom_geometry():
    rows,masses,names=study_inputs()
    masses["axes"][names[0]]["drive"]="different"
    with pytest.raises(ValueError,match="does not match"):
        drive_mount_gravity(rows,masses,{"home":[0.]*6})
    masses["axes"][names[0]]["drive"]=rows[0]["drive"]
    with pytest.raises(ValueError,match="in-range"):
        drive_mount_gravity(rows,masses,{"bad":[100.]*6})
    rows[-1]["length_change_m"]=-.001
    with pytest.raises(ValueError,match="common layout and geometry"):
        drive_mount_gravity(rows,masses,{"home":[0.]*6})
