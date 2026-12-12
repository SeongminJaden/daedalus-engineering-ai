"""Read back the artifacts supplied to CAD and simulation consumers."""
import json
import math
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

from geometry.cad_export.hollow_rect import import_step, solid_bounding_box_m, solid_volume_m3
from geometry.cad_export.kernel import find_kernel
from projects.manipulator.wall_export import _check_mass_properties, export_selected


def test_wall_export_cli_matches_nominal_geometry_and_simulation_mass(tmp_path):
    kernel = find_kernel()
    if kernel is None:
        pytest.skip("optional CAD kernel required for STEP round trip")
    dest = tmp_path / "arm"
    result = subprocess.check_output([
        sys.executable, "-m", "projects.manipulator.wall_sizing", "--upper-walls-m", ".003", ".004",
        "--forearm-walls-m", ".003", "--wall-undersize-m", ".0002", ".0002",
        "--limits-nm", "10", "32", "21", "5", "8", "5", "--target-kg", "3", "--tool-mass-kg", ".5",
        "--tool-com-m", ".08", ".04", "0", "--stress-limit-pa", "1320000", "--tool-limit-m", ".000060",
        "--export-selected", str(dest), "--export-pose-rad", ".3", ".4", "-.8", ".2", ".5", "-.3", "--qualify-export-pose", "--min-stock-clearance-m", ".060"])
    chosen = json.loads(result)["selected"]
    doc = json.loads((dest / "manifest.json").read_text())
    urdf = ET.parse(dest / doc["urdf"])
    for name, thickness in (("upper_arm", .004), ("forearm", .003)):
        part = doc["parts"][name]
        solid = import_step(dest / part["file"], kernel)
        length, height, width = solid_bounding_box_m(solid, kernel)
        volume = solid_volume_m3(solid, kernel)
        expected = length * (height*width - (height-2*thickness)*(width-2*thickness))
        assert volume == pytest.approx(expected, rel=1e-7)
        assert part["wall_m"] == thickness
        mass = float(urdf.find(f".//link[@name='{name}']/inertial/mass").get("value"))
        assert mass == pytest.approx(volume * doc["density_kg_m3"], rel=1e-9)
        measured = part["step_readback"]
        assert measured["center_of_mass_link_m"] == pytest.approx([length/2, 0, 0], abs=1e-9)
        inertial = urdf.find(f"./link[@name='{name}']/inertial")
        tensor = measured["centroidal_inertia_kg_m2"]
        for axis, value in tensor.items():
            assert value == pytest.approx(float(inertial.find("inertia").get(axis)), abs=1e-12)
        # Fault injections leave mass/volume intact.
        inertial.find("inertia").set("ixz", ".00001")
        with pytest.raises(ValueError, match="centroidal ixz"):
            _check_mass_properties(dest / part["file"], inertial, doc["density_kg_m3"], kernel)
        inertial.find("origin").set("xyz", "0 0 0")
        with pytest.raises(ValueError, match="center of mass"):
            _check_mass_properties(dest / part["file"], inertial, doc["density_kg_m3"], kernel)
    posed = doc["posed_assembly"]
    clearance = posed["stock_clearance"]
    assert clearance["acceptance"]["passes"] and clearance["acceptance"]["spare_m"] == pytest.approx(.008514362)
    assert clearance["acceptance"] == json.loads(result)["export_clearance_acceptance"]
    assert len(clearance["pairs"]) == 10
    assert clearance["closest_pairs"] == [["wrist_roll_body", "tool_flange"]]
    assert clearance["min_distance_m"] == pytest.approx(.068514362)
    assert all(p["status"] == "separated" for p in clearance["pairs"])
    qualification = posed["qualification"]
    assert qualification["status"] == "qualified_static"
    assert set(qualification["endpoints"]) == {"nominal", "upper_reduced", "forearm_reduced", "both_reduced"}
    assert qualification["scope"]["poses_rad"] == {"export_pose": [.3,.4,-.8,.2,.5,-.3]}
    assert qualification["scope"]["target_kg"] == 3
    nominal = qualification["endpoints"]["nominal"]
    assert nominal["peak_root_stress_pa"] == pytest.approx(1160424.93)
    assert len(nominal["joint_requirements"]) == 6
    assert (dest / posed["file"]).is_file() and len(posed["center_of_mass_world_m"]) == 6
    # Shoulder is 150 mm above the base. J1 rotates about y, J2 about local z.
    half = doc["parts"]["upper_arm"]["length_m"] / 2
    expected = [half*math.cos(.4)*math.cos(.3), .15+half*math.sin(.4), -half*math.cos(.4)*math.sin(.3)]
    assert posed["center_of_mass_world_m"]["upper_arm"] == pytest.approx(expected, abs=1e-9)
    moving = [joint.find("child").get("link") for joint in urdf.findall("joint") if joint.get("type") == "revolute"]
    masses = [float(urdf.find(f".//link[@name='{name}']/inertial/mass").get("value")) for name in moving]
    assert len(masses) == 6 and sum(masses) == pytest.approx(chosen["arm_link_mass_kg"])


def test_no_candidate_and_stale_mass_leave_no_bundle(tmp_path):
    dest = tmp_path / "arm"
    with pytest.raises(ValueError, match="qualifying"):
        export_selected(None, dest)
    stale = dict(passes=True, upper_wall_m=.004, forearm_wall_m=.003, arm_link_mass_kg=0)
    with pytest.raises(ValueError, match="mass"):
        export_selected(stale, dest)
    assert not dest.exists()
    dest.mkdir()
    with pytest.raises(FileExistsError):
        export_selected(stale, dest)


@pytest.mark.parametrize("pose", [[0]*5, [0]*5+[float("nan")], [10]*6])
def test_invalid_assembly_export_pose_leaves_no_output(tmp_path, pose):
    selected = dict(passes=True, upper_wall_m=.004, forearm_wall_m=.003, arm_link_mass_kg=1.950296981538461)
    with pytest.raises(ValueError, match="joint angles"):
        export_selected(selected, tmp_path / "arm", pose_rad=pose)
    assert not (tmp_path / "arm").exists()

def test_pose_qualification_changes_selection_and_reuses_matching_waypoint(tmp_path):
    from projects.manipulator.wall_sizing import select_for_export
    opts = dict(upper_walls_m=[.003], forearm_walls_m=[.003], stress_limit_pa=1.28e6,
                tool_limit_m=.01, limits_nm=[100]*6, target_kg=3, tool_mass_kg=.5,
                tool_com_m=(.08,.04,0), waypoints={"folded": [0,.5,-1,0,.5,0]})
    geometry = select_for_export(opts, [0]*6, False)
    assert geometry["selected"] and geometry["export_pose_qualification"] == {"status": "geometry_only"}
    checked = select_for_export(opts, [0]*6, True)
    assert checked["selected"] is None and checked["export_pose_qualification"]["status"] == "no_qualifying_design"
    assert checked["candidates"][0]["stress_pose"] == "export_pose"
    prior = select_for_export(opts, opts["waypoints"]["folded"], False)
    assert prior["export_pose_qualification"]["waypoint"] == "folded" and len(prior["poses_rad"]) == 1

    with pytest.raises(ValueError, match="does not match"):
        export_selected(prior["selected"], tmp_path / "stale", pose_rad=[0]*6,
                        qualification=prior["export_pose_qualification"])


def test_stock_distance_excludes_the_empty_cavity_and_distinguishes_touch_and_overlap():
    pytest.importorskip("OCP")
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt
    from projects.manipulator.stock_clearance import _measure

    def box(x, y, z, length, height, width):
        return BRepPrimAPI_MakeBox(gp_Pnt(x,y,z), length,height,width).Shape()

    block = box(0,0,0,10,10,10)
    tube = BRepAlgoAPI_Cut(block, box(-1,1,1,12,8,8)).Shape()
    inside_bore = _measure(tube, box(4,4,4,2,2,2))
    assert inside_bore["distance_m"] == pytest.approx(.003)
    assert math.dist(*inside_bore["witness_world_m"]) == pytest.approx(.003)
    assert inside_bore["status"] == "separated"
    contact = _measure(block, box(10,0,0,10,10,10))
    assert contact["status"] == "within_contact_tolerance" and contact["overlap_volume_m3"] == 0
    overlap = _measure(block, box(9,0,0,10,10,10))
    assert overlap["status"] == "overlap" and overlap["distance_m"] == 0
    assert overlap["overlap_volume_m3"] == pytest.approx(100e-9)


def test_clearance_gate_rejects_contact_at_zero_and_admits_exact_positive_boundary():
    from projects.manipulator.stock_clearance import assess_clearance
    measured = dict(min_distance_m=.01, contact_tolerance_m=1e-8, closest_pairs=[["a", "c"]],
                    pairs=[dict(links=["a", "c"], distance_m=.01, status="separated")])
    assert assess_clearance(measured, .01)["passes"]
    assert not assess_clearance(measured, .010001)["passes"]
    for status in ("within_contact_tolerance", "overlap"):
        measured["min_distance_m"] = 0
        measured["pairs"][0].update(distance_m=0., status=status)
        assert not assess_clearance(measured, 0)["passes"]


def test_clearance_gate_cli_withholds_rejected_bundle(tmp_path):
    if find_kernel() is None:
        pytest.skip("optional CAD kernel required")
    dest = tmp_path / "bundle"
    cmd = [sys.executable, "-m", "projects.manipulator.wall_sizing", "--upper-walls-m", ".004",
           "--forearm-walls-m", ".003", "--limits-nm", *(["100"]*6), "--stress-limit-pa", "1e8",
           "--tool-limit-m", ".1", "--export-selected", str(dest), "--export-pose-rad", "0", "-1.4",
           "-2.2", "0", "0", "0", "--min-stock-clearance-m", "0"]
    run = subprocess.run(cmd, capture_output=True, text=True)
    assert run.returncode == 2 and list(tmp_path.iterdir()) == []
    failure = json.loads(run.stdout)["export_clearance_acceptance"]
    pair = next(p for p in failure["failed_pairs"] if p["links"] == ["base_column", "forearm"])
    assert not failure["passes"] and pair["status"] == "overlap"
    assert pair["overlap_volume_m3"] == pytest.approx(950.696e-9, rel=1e-5)


@pytest.mark.parametrize("threshold,pose", [(0, None), (-1,[0]*6), (float("nan"),[0]*6), (float("inf"),[0]*6)])
def test_clearance_gate_rejects_invalid_inputs_before_writing(tmp_path, threshold, pose):
    with pytest.raises(ValueError, match="finite nonnegative"):
        export_selected({"passes": True}, tmp_path / "arm", pose_rad=pose, min_stock_clearance_m=threshold)
    assert list(tmp_path.iterdir()) == []


def test_sampled_motion_detects_interior_overlap_missed_by_both_endpoints(tmp_path):
    if find_kernel() is None:
        pytest.skip("optional CAD kernel required")
    cmd = [sys.executable, "-m", "projects.manipulator.wall_sizing", "--upper-walls-m", ".004",
           "--forearm-walls-m", ".003", "--limits-nm", *(["100"]*6), "--stress-limit-pa", "1e8",
           "--tool-limit-m", ".1", "--export-selected", str(tmp_path / "out"), "--export-pose-rad",
           "0", "1.4", "-2.2", "0", "0", "0", "--clearance-from-rad", "0", "-2.8", "-2.2", "0", "0", "0",
           "--min-stock-clearance-m", ".05", "--clearance-samples"]
    failure = subprocess.run(cmd + ["3"], capture_output=True, text=True)
    assert failure.returncode == 2 and list(tmp_path.iterdir()) == []
    assessment = json.loads(failure.stdout)["export_clearance_acceptance"]
    assert assessment["sample_min_distances_m"] == pytest.approx([.07906253, 0, .07906253])
    midpoint, = assessment["failed_samples"]
    assert midpoint["index"] == 1 and midpoint["fraction"] == .5
    assert midpoint["joints_rad"][1] == pytest.approx(-.7)
    failed = {tuple(p["links"]): p for p in midpoint["acceptance"]["failed_pairs"]}
    assert failed["base_column", "forearm"]["status"] == "overlap"
    assert failed["base_column", "wrist_roll_body"]["distance_m"] == pytest.approx(.007253025647)
    success = subprocess.run(cmd + ["2"], check=True, capture_output=True, text=True)
    report = json.loads(success.stdout)["export_clearance_acceptance"]
    assert report["passes"] and report["sample_count"] == 2
    handoff = json.loads((tmp_path / "out" / "manifest.json").read_text())
    assert handoff["posed_assembly"]["sampled_stock_clearance"]["acceptance"] == report


@pytest.mark.parametrize("start,count", [([0]*6,1), ([0]*6,18), (None,3), ([0]*6,None), ([9]*6,3)])
def test_invalid_motion_inputs_leave_no_bundle(tmp_path,start,count):
    selected = dict(passes=True, upper_wall_m=.004, forearm_wall_m=.003, arm_link_mass_kg=1.950296981538461)
    with pytest.raises(ValueError, match="clearance|Clearance"):
        export_selected(selected, tmp_path / "out", pose_rad=[0]*6, clearance_from_rad=start, clearance_samples=count)
    assert list(tmp_path.iterdir()) == []


def test_static_clearance_samples_change_wall_selection_and_match_cad_samples(tmp_path):
    if find_kernel() is None:
        pytest.skip("optional CAD kernel required")
    waypoints = tmp_path / "poses.json"
    waypoints.write_text('{"start":[0,-1,0,0,0,0]}')
    cmd = [sys.executable, "-m", "projects.manipulator.wall_sizing", "--upper-walls-m", ".003", ".004",
           "--forearm-walls-m", ".003", "--limits-nm", *(["100"]*6), "--stress-limit-pa", "1280000",
           "--tool-limit-m", ".000055", "--target-kg", "3", "--tool-mass-kg", ".5", "--tool-com-m", ".08", ".04", "0",
           "--export-pose-rad", "0", "1", "0", "0", "0", "0", "--clearance-from-rad", "0", "-1", "0", "0", "0", "0",
           "--qualify-clearance-samples", "--waypoints", str(waypoints)]
    for count, upper in ((2,.003), (3,.004)):
        dest = tmp_path / f"arm-{count}"
        run = subprocess.run(cmd + ["--clearance-samples", str(count), "--export-selected", str(dest)],
                             check=True, capture_output=True, text=True)
        summary = json.loads(run.stdout)
        assert summary["selected"]["upper_wall_m"] == upper
        posed = json.loads((dest / "manifest.json").read_text())["posed_assembly"]
        segment = posed["qualification"]["sampled_segment"]
        static = segment["samples"]
        assert len(segment["governing_joint_torques"]) == 6
        combined = segment["torque_and_displacement_payload_interval"]
        assert combined["feasible"] and combined["upper_witness"]["constraint"] == "displacement"
        capacity = segment["torque_only_payload_interval"]
        assert capacity["max_payload_kg"] >= capacity["target_kg"] and capacity["upper_witness"]["joint"]
        cad = posed["sampled_stock_clearance"]["samples"]
        assert [s["joints_rad"] for s in static] == [c["joints_rad"] for c in cad]
        assert [s["fraction"] for s in static] == [c["fraction"] for c in cad]
        assert static[0]["waypoint"] == "start" and all(s["endpoints"]["nominal"]["passes"] for s in static)
        if count == 3:
            shoulder = segment["governing_joint_torques"]["j2_shoulder"]
            assert shoulder["sample_index"] == 1 and shoulder["required_nm"] == pytest.approx(31.56329125)
            rejected, _ = summary["candidates"]
            assert not rejected["displacement_passes"] and not rejected["stress_passes"]
            center = static[1]["endpoints"]["nominal"]
            assert center["peak_root_stress_pa"] == pytest.approx(1179134.995)
            assert center["peak_tool_displacement_m"] == pytest.approx(50.56755475e-6)


def test_export_mass_budget_rejection_reports_shortfall_before_cad(tmp_path):
    dest = tmp_path / "arm"
    args = [sys.executable, "-m", "projects.manipulator.wall_sizing", "--upper-walls-m", ".004",
            "--forearm-walls-m", ".003", "--limits-nm", *(["100"]*6), "--stress-limit-pa", "1e8",
            "--tool-limit-m", ".1", "--required-reserve-kg", ".2", "--link-mass-budget-kg", "1.9",
            "--export-selected", str(dest)]
    run = subprocess.run(args, capture_output=True, text=True)
    assert run.returncode == 2 and "exceeds link mass budget" in run.stderr
    assert json.loads(run.stdout)["link_mass_budget"]["minimum_shortfall_kg"] == pytest.approx(.05029698154)
    assert not dest.exists()


def test_minimum_displacement_choice_reaches_step_urdf_and_manifest(tmp_path):
    if find_kernel() is None:
        pytest.skip("optional CAD kernel required")
    dest = tmp_path / "stiffer"
    args = [sys.executable, "-m", "projects.manipulator.wall_sizing", "--upper-walls-m", ".003", ".004",
            "--forearm-walls-m", ".003", ".004", "--limits-nm", *(["100"]*6), "--stress-limit-pa", "1320000",
            "--tool-limit-m", ".00006", "--target-kg", "3", "--tool-mass-kg", ".5", "--tool-com-m", ".08", ".04", "0",
            "--required-reserve-kg", ".2", "--wall-undersize-m", ".0001", ".0001", "--link-mass-budget-kg", "2.05"]
    default = json.loads(subprocess.check_output(args))
    assert default["selection_objective"] == "min-mass" and default["selected"]["forearm_wall_m"] == .003
    report = json.loads(subprocess.check_output(args + ["--selection-objective", "min-worst-displacement",
                  "--export-selected", str(dest), "--export-pose-rad", *(["0"]*6), "--qualify-export-pose"]))
    selected = report["selected"]
    assert selected["upper_wall_m"] == selected["forearm_wall_m"] == .004
    manifest = json.loads((dest / "manifest.json").read_text())
    assert manifest["selection_objective"] == report["selection_objective"]
    assert manifest["selection_result"] == report["selection_result"]
    score = manifest["selection_result"]
    assert score["worst_displacement_m"] == pytest.approx(49.721057224e-6)
    assert score["witness"]["load_case"] == "reserve" and score["witness"]["endpoint"] == "both_reduced"
    assert manifest["parts"]["forearm"]["wall_m"] == selected["forearm_wall_m"]
    urdf = ET.parse(dest / "arm.urdf")
    assert float(urdf.find("./link[@name='forearm']/inertial/mass").get("value")) == pytest.approx(
        manifest["parts"]["forearm"]["step_readback"]["mass_kg"])
    assert manifest["posed_assembly"]["qualification"]["endpoints"]["nominal"]["forearm_wall_m"] == .004


def test_export_keeps_paired_structural_acceptance_and_matches_step_stock(tmp_path):
    from projects.manipulator.wall_sizing import select_walls

    kernel = find_kernel()
    if kernel is None:
        pytest.skip("optional CAD kernel required for STEP round trip")
    opts = dict(upper_walls_m=[.004], forearm_walls_m=[.003], target_kg=20., required_reserve_kg=1.,
                stress_limit_pa=30e6, tool_limit_m=.002, limits_nm=[600]*6,
                payload_com_m=(.05,.12,0), waypoints={"bent":[0,.5,-1,0,.5,0]},
                service_payload_range_kg=[10.,35.], elastic_play_spans=[("j2_shoulder",0.)],
                elastic_play_limit_m=.002, paired_increase_limits=(5e6,41.93e-6), paired_bending_depth=3)
    stock = select_walls(**opts)["selected"]
    directory = tmp_path / "qualified"
    export_selected(stock, directory)
    doc = json.loads((directory / "manifest.json").read_text())
    evidence = doc["paired_structural_qualification"]
    assert evidence == stock["paired_structural_qualification"]
    assert evidence["reference_wall_m"] == {"upper_arm":.004, "forearm":.004}
    assert {p["payload_kg"] for p in evidence["point_cases"]} == {20.,21.}
    assert evidence["service"]["status"] == "within_limits"
    assert evidence["service"]["bending_upper_bound"]["bound_m"] == pytest.approx(41.882318e-6)
    part = doc["parts"]["forearm"]
    solid = import_step(directory / part["file"],kernel)
    t = evidence["nominal_stock"]["forearm_wall_m"]
    w,h = part["outer_width_m"],part["outer_height_m"]
    assert solid_volume_m3(solid,kernel) == pytest.approx(part["length_m"]*(w*h-(w-2*t)*(h-2*t)), rel=1e-8)
    assert ET.parse(directory / doc["urdf"]).find(".//link[@name='forearm']") is not None
    stale = dict(evidence, nominal_stock=dict(evidence["nominal_stock"], forearm_wall_m=.002))
    with pytest.raises(ValueError, match="Paired structural"):
        export_selected(dict(stock, paired_structural_qualification=stale),tmp_path / "blocked")
    assert not (tmp_path / "blocked").exists()


def test_scenario_export_rejects_missing_or_mismatched_paired_evidence(tmp_path):
    from projects.manipulator.wall_sizing import select_walls
    stock = select_walls([.004],[.003],9e6,.00032,[300]*6,target_kg=20.,
                         paired_increase_limits=(2e6,40e-6))["selected"]
    evidence = stock["paired_structural_qualification"]
    selected = {field:stock[field] for field in ("upper_wall_m","forearm_wall_m","arm_link_mass_kg","passes")}
    scope = {"paired_increase_limits":evidence["limits"]}
    case = dict(payload_com_m=[0.,0.,0.], target_endpoints={"nominal":selected})
    for record in (None, dict(evidence,payload_com_m=[.1,0,0]),
                   dict(evidence,nominal_stock=dict(evidence["nominal_stock"],forearm_wall_m=.002))):
        updated = case if record is None else dict(case,paired_structural_qualification=record)
        handoff = dict(selected,scenario_qualification=dict(scope=scope,cases={"center":updated}))
        with pytest.raises(ValueError, match="[Pp]aired structural"):
            export_selected(handoff,tmp_path/"blocked")
        assert not (tmp_path/"blocked").exists()


def test_archived_inertia_audit_reads_actual_files_and_declared_tube_geometry(tmp_path):
    from projects.manipulator.wall_export import audit_stock_inertia
    from projects.manipulator.wall_sizing import select_walls

    if find_kernel() is None:
        pytest.skip("optional CAD kernel required for STEP round trip")
    selected = select_walls([.004],[.003],9e6,.00032,[300]*6,target_kg=20.)["selected"]
    directory = tmp_path/"stock"
    manifest = export_selected(selected, directory)
    path = directory/"manifest.json"
    # An archived readback alone cannot certify the files currently on disk.
    manifest["parts"]["forearm"]["step_readback"] = {}
    path.write_text(json.dumps(manifest))
    verified = audit_stock_inertia(directory)["parts"]["forearm"]
    assert verified["centroidal_inertia_kg_m2"]["ixx"] == pytest.approx(.000328167, abs=1e-9)
    stem = manifest["parts"]["forearm"]
    stem["wall_m"] = .002
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="specified hollow stock"):
        audit_stock_inertia(directory)
    stem["wall_m"] = .003
    path.write_text(json.dumps(manifest))
    # Replace axial inertia with a solid envelope at exactly the same mass.
    urdf_path = directory/"arm.urdf"
    doc = ET.parse(urdf_path)
    tensor = doc.find("./link[@name='forearm']/inertial/inertia")
    envelope_ixx = verified["mass_kg"] * (stem["outer_height_m"]**2 + stem["outer_width_m"]**2)/12
    assert envelope_ixx < verified["centroidal_inertia_kg_m2"]["ixx"]
    tensor.set("ixx",str(envelope_ixx))
    doc.write(urdf_path)
    with pytest.raises(ValueError, match="centroidal ixx"):
        audit_stock_inertia(directory)


def test_revolute_travel_and_placeholder_metadata_are_audited_independently():
    from core.assembly.urdf import UNMODELLED_LIMIT, assembly_to_urdf
    from core.materials import get_material
    from projects.manipulator.arm import build_arm
    from projects.manipulator.wall_export import _check_tool_kinematics

    arm = build_arm()
    xml = assembly_to_urdf(arm, get_material(arm.material_id).density_kg_m3,envelopes=True)
    report = _check_tool_kinematics(ET.fromstring(xml), arm, {"primary":[0]*6})
    assert report["joint_travel_rad"] == {j.name:dict(lower_rad=j.lower_limit,upper_rad=j.upper_limit)
                                         for j in arm.actuated_joints()}
    assert report["urdf_effort_velocity"] == dict(role="unmodelled_placeholder",effort_nm=UNMODELLED_LIMIT,
                                                 velocity_rad_s=UNMODELLED_LIMIT)
    for attribute, replacement in (("lower", "-3.13"), ("upper", None), ("effort","182"), ("velocity","2")):
        root = ET.fromstring(xml)
        limit = root.find("./joint[@name='j3_elbow']/limit")
        if replacement is None:
            del limit.attrib[attribute]
        else:
            limit.set(attribute,replacement)
        with pytest.raises(ValueError,match=f"{attribute}.*j3_elbow"):
            _check_tool_kinematics(root,arm,{"primary":[0]*6})
    root = ET.fromstring(xml)
    joint = root.find("./joint[@name='j2_shoulder']")
    joint.remove(joint.find("limit"))
    with pytest.raises(ValueError,match="limit element at j2_shoulder"):
        _check_tool_kinematics(root,arm,{"primary":[0]*6})
