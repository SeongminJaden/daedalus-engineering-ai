"""Independent box subtraction and parallel-axis checks for elbow startup."""
import pytest

from projects.manipulator.arm import Section, build_arm
from projects.manipulator.startup_torque import startup_torque


def test_thinner_forearm_elbow_inertia_matches_hollow_prism_about_root():
    result = startup_torque([0]*6, "j3_elbow", 4., payload_kg=20., ratio=55.,
                            section_overrides={"forearm":Section(.07,.05,.003)})
    length = build_arm().link("forearm").length_m
    def inertia_at_root(width,height):
        mass = 2670*length*height*width
        return mass*(length**2+height**2)/12 + mass*(length/2)**2
    # Outer prism cancels; only the cavity expands between these gauges.
    inertia_delta = inertia_at_root(.05-.008,.07-.008)-inertia_at_root(.05-.006,.07-.006)
    before, after = result["baseline"], result["candidate"]
    assert after["joint_load_inertia_kg_m2"]-before["joint_load_inertia_kg_m2"] == pytest.approx(inertia_delta)
    assert after["motor_reflected_load_inertia_kg_m2"] == pytest.approx(after["joint_load_inertia_kg_m2"]/55**2)
    elbow = after["joints"]["j3_elbow"]
    assert elbow["acceleration_nm"]-before["joints"]["j3_elbow"]["acceleration_nm"] == pytest.approx(4*inertia_delta)
    assert elbow["required_output_nm"] == pytest.approx(94.6260959724)
    assert after["joints"]["j2_shoulder"]["acceleration_nm"] == pytest.approx(19.7976364753)


def test_signed_startup_and_tip_payload_energy():
    q = [0]*6
    joint = "j3_elbow"
    forward = startup_torque(q,joint,4.,payload_kg=20.)["baseline"]
    reverse = startup_torque(q,joint,-4.,payload_kg=20.)["baseline"]
    bare = startup_torque(q,joint,0.)["baseline"]
    arm = build_arm()
    # In the extended pose all distal lengths sum to the radial tip lever arm.
    distal = ["forearm","wrist_roll_body","wrist_pitch_body","tool_flange"]
    radius = sum(arm.link(name).length_m for name in distal)
    assert forward["joint_load_inertia_kg_m2"] - bare["joint_load_inertia_kg_m2"] == pytest.approx(20*radius**2)
    for name, row in forward["joints"].items():
        assert reverse["joints"][name]["acceleration_nm"] == -row["acceleration_nm"]
        assert reverse["joints"][name]["gravity_nm"] == row["gravity_nm"]
        assert bare["joints"][name]["acceleration_nm"] == 0.
    with pytest.raises(ValueError, match="acceleration"):
        startup_torque(q, joint, float("nan"))
