import json
from pathlib import Path

import numpy as np
import pytest

from core.assembly import forward_kinematics, gravity_vector, transform_point
from physics.dynamics.equations import gravity_torques
from projects.manipulator import embodiment_cartesian_shelf_structure as study


def test_stationary_load_comes_from_mass_centres_and_matches_torque():
    bc = study.base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(), -.02)
    q = np.array([.1,-.35,.61,.2,-.15,.25])
    zero = np.zeros_like(q)
    fk = forward_kinematics(arm,q)
    frame = fk.link_transforms["forearm"]
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    force, moment = np.zeros(3), np.zeros(3)
    for joint in arm.ordered_joints()[elbow:]:
        link = arm.link(joint.child)
        centre = transform_point(fk.link_transforms[link.name],link.com_local())
        weight = link.mass_kg(2700.) * gravity_vector()
        force += weight
        moment += np.cross(centre - frame[:3,3],weight)
    force, moment = frame[:3,:3].T @ force, frame[:3,:3].T @ moment
    link = arm.link("forearm")
    props = link.genome.section_properties()
    geometry = link.genome.section
    expected_stress = (abs(force[0])/props.area_m2
                       + abs(moment[2])*geometry.outer_height_m/(2*props.i_x_m4)
                       + abs(moment[1])*geometry.outer_width_m/(2*props.i_y_m4))
    p = study.section(arm)
    torque = gravity_torques(arm,q,2700.)
    args = (arm,(p["length_m"],p["ei_y_nm2"],p["ei_z_nm2"]),elbow,q,zero,zero)
    result, discrepancy = study.response(*args,torque)
    assert result["peak_stress_pa"] == pytest.approx(expected_stress,abs=1e-8)
    assert discrepancy < 1e-10 and result["tip_displacement_m"] > 0
    torque[elbow] += .1
    with pytest.raises(ValueError,match="elbow torque"):
        study.response(*args,torque)


def test_archived_states_switches_peaks_and_task_failures():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-shelf-structure-v1.json"
    report = json.loads(path.read_bytes())
    parent = study.base.retime.policy.segments.load(*study.SOURCE)
    digest = study.base.retime.policy.learned.bc._digest
    assert report["sources"][study.SOURCE[0]] == study.SOURCE[1]
    for c,src in zip(report["cases"],parent["cases"],strict=True):
        assert c["design_sha256"] == src["design_sha256"] and c["reference_sha256"] == src["reference_sha256"]
        for t,s in zip(c["trials"],src["trials"],strict=True):
            for r,ctrl in zip(t["runs"],s["runs"],strict=True):
                assert r["source_run_sha256"] == digest(ctrl)
                assert r["sites"] == ctrl["sites"] and r["passes_all"] == ctrl["passes_all"]
                assert r["failure"] == ctrl["failure"]
                assert r["max_deadline_discrepancy_m"] <= 1e-12 and r["max_elbow_residual_nm"] <= 1e-8
                samples = r["samples"]
                assert [x[0] for x in samples if x[1]=="right"] == [c["time_s"] for c in ctrl["commands"]]
                assert [x[0] for x in samples if x[1]=="left"] == [c["time_s"] for c in ctrl["commands"][1:]]+[ctrl["sites"][-1]["time_s"]]
                for index,key in ((2,"peak_stress_pa"),(3,"tip_displacement_m")):
                    peak = max(samples,key=lambda x:x[index])
                    w = r["peaks"][key]
                    assert (w["time_s"],w["side"],w[key]) == (peak[0],peak[1],peak[index])


def test_fresh_short_clone_reconstruction_and_false_stop_rejection():
    load = study.base.retime.policy.segments.load
    parent = load(*study.SOURCE)
    case = next(c for c in parent["cases"] if c["policy"]=="clone" and c["forearm_delta_m"] < 0)
    route = next(r for r in load(*study.base.retime.SOURCE)["records"] if r["record_id"]==case["record_id"])
    bc = study.base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),case["forearm_delta_m"])
    trial = case["trials"][0]
    run = trial["runs"][0]
    def replay(control):
        return study.replay(arm,route["policies"]["clone"],trial["segment_s"],control,study.section(arm))
    with pytest.raises(ValueError,match="termination"):
        replay({**run,"failure":{"time_s":1/run["plant_hz"],"status":"nonfinite_or_travel_failure"}})
    report = json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-shelf-structure-v1.json").read_bytes())
    archived = next(c for c in report["cases"] if c["record_id"]==case["record_id"] and c["policy"]=="clone")
    assert replay(run) == archived["trials"][0]["runs"][0]
