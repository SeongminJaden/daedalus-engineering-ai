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


def test_static_component_replay_separate_centers_and_opposing_moment():
    from core.assembly import forward_kinematics
    from projects.manipulator.startup_torque import _changed_forearm_length
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10,blocked_output_transfer_factor=.5,motor_torque_rating_nm=200,output_torque_rating_nm=1000)
    masses["axes"][names[2]].update(mass_kg=1.)
    load=dict(tool_mass_kg=2.,tool_com_m=[.03,0,0],payload_kg=1.,payload_com_m=[-1.,0,0])
    q=[0.]*6
    out=drive_mount_gravity(rows,masses,{"home":q},static_loads=load)
    static=out["static_holding"]
    j=static["poses"]["home"]["joints"][names[1]]
    fk=forward_kinematics(_changed_forearm_length(build_arm(),.004),q)
    lever=fk.tool_position()[0]-fk.joint_origins[names[1]][0]
    c=j["components_nm"]
    assert c["tool_nm"]==pytest.approx(2*9.80665*(lever+.03))
    assert c["workpiece_nm"]==pytest.approx(9.80665*(lever-1.)) and c["workpiece_nm"]<0
    assert c["drive_housing_nm"]==out["poses"]["home"]["holding_increment_nm"][names[1]]
    assert j["signed_holding_nm"]==pytest.approx(sum(c.values()))
    assert j["signed_motor_holding_nm"]==pytest.approx(j["signed_holding_nm"]/5)
    assert static["all_peak_checks_pass"] and static["all_continuous_proxy_checks_pass"] is None
    zero=drive_mount_gravity(rows,masses,{"home":q},static_loads=dict(load,tool_mass_kg=0.,payload_kg=0.))
    assert zero["static_holding"]["poses"]["home"]["joints"][names[1]]["signed_holding_nm"]==pytest.approx(c["drive_housing_nm"]+c["link_self_weight_nm"])


def test_static_gearbox_and_motor_caps_and_section_validation():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10,blocked_output_transfer_factor=.5,motor_torque_rating_nm=1000,
                   motor_continuous_torque_nm=0.,output_torque_rating_nm=1000)
    load=dict(tool_mass_kg=0.,tool_com_m=[0.]*3,payload_kg=1.,payload_com_m=[0.]*3)
    rows[1]["output_torque_rating_nm"]=.1
    rows[2]["motor_torque_rating_nm"]=.02
    assess=drive_mount_gravity(rows,masses,{"home":[0.]*6},static_loads=load)["static_holding"]
    shoulder,elbow=[assess["poses"]["home"]["joints"][k] for k in names[1:3]]
    assert shoulder["limiting_criteria"]==["gearbox_output"] and shoulder["gearbox_headroom_nm"]<0
    assert elbow["limiting_criteria"]==["blocked_motor_peak"] and elbow["motor_peak_output_headroom_nm"]<0
    assert not assess["all_peak_checks_pass"] and not assess["all_continuous_proxy_checks_pass"]
    load["section_overrides_m"]={"forearm":[.03,.03,.002]}
    with pytest.raises(ValueError,match="non-forearm"):
        drive_mount_gravity(rows,masses,{"home":[0.]*6},static_loads=load)


def test_payload_intersection_opposing_moments_constant_rows_ties_and_missing_caps():
    from fractions import Fraction
    from projects.manipulator.drive_mount_gravity import _payload_range
    def terms(bias,slope,cap):
        return Fraction(bias),Fraction(slope),Fraction(cap) if cap is not None else None,["gearbox_output"]
    cases={("shoulder","a"):terms(-5,2,3),("elbow","b"):terms(0,-1,4),("roll","a"):terms(1,0,1)}
    result=_payload_range(cases)
    assert (result["minimum_payload_kg"],result["maximum_payload_kg"])==(1.,4.)
    assert result["lower_witnesses"][0]["rating_side"]=="negative"
    assert {(w["joint"],w["rating_side"]) for w in result["upper_witnesses"]}=={("shoulder","positive"),("elbow","negative")}
    assert _payload_range({("fixed","a"):terms(0,0,0)})["maximum_payload_kg"] is None
    cases["roll","a"]=terms(-2,0,1)
    assert _payload_range(cases)["constant_overloads"][0]["rating_side"]=="negative"
    assert _payload_range(cases)["status"]=="infeasible"
    cases["roll","a"]=terms(0,1,None)
    assert _payload_range(cases)["status"]=="unassessed"
    cases["roll","a"]=terms(0,1,.5)
    assert _payload_range(cases)["status"]=="infeasible" and not _payload_range(cases)["constant_overloads"]


def test_static_payload_boundary_replays_forward_at_same_center_for_both_ratings():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=4.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=50.,
                   output_torque_rating_nm=80.,motor_continuous_torque_nm=15.)
    load=dict(tool_mass_kg=.5,tool_com_m=[.05,0.,0.],payload_kg=0.,payload_com_m=[.07,.05,0.])
    poses={"extended":[0.]*6,"bent":[0.,.5,-.9,.2,.3,0.]}
    def run(mass,size=False):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(load,payload_kg=mass),size_static_payload=size)["static_holding"]
    sizes=run(0,True)["payload_capacity"]
    for mode,check in (("peak","all_peak_checks_pass"),("continuous_proxy","all_continuous_proxy_checks_pass")):
        cap=sizes[mode]
        assert cap["status"]=="feasible" and len(cap["per_joint"])==6
        endpoint=cap["maximum_payload_kg"]
        assert endpoint>0 and run(endpoint)[check]
        assert not run(math.nextafter(endpoint,math.inf))[check]
    del rows[0]["motor_continuous_torque_nm"]
    missing=run(0,True)["payload_capacity"]
    assert missing["peak"]["status"]=="feasible" and missing["continuous_proxy"]["status"]=="unassessed"
    assert missing["continuous_proxy"]["per_joint"][names[1]]["status"]=="feasible"


def test_absolute_payload_coordinate_boundaries_replay_and_zero_mass_is_unbounded():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=1000.,
                   output_torque_rating_nm=1000.,motor_continuous_torque_nm=200.)
    # Extended roll axis points along x. A z offset produces -m*g*z,
    # while the arm and centered loads have no roll moment.
    j=names[-1]
    rows[-1].update(output_torque_rating_nm=9.80665,motor_continuous_torque_nm=.980665)
    poses={"extended":[0.]*6}
    load=dict(tool_mass_kg=0.,tool_com_m=[0.,0.,0.],payload_kg=2.,payload_com_m=[.05,.01,0.])
    def compute(c,axis=None,mass=2.):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(load,payload_kg=mass,payload_com_m=[.05,.01,c]),
                                  size_payload_com_axis=axis)["static_holding"]
    report=compute(0.,"z")["payload_com_capacity"]
    for mode,maximum,check in (("peak",.5,"all_peak_checks_pass"),("continuous_proxy",.25,"all_continuous_proxy_checks_pass")):
        r=report[mode]
        assert r["minimum_coordinate_m"]==pytest.approx(-maximum) and r["maximum_coordinate_m"]==pytest.approx(maximum)
        assert r["upper_witnesses"][0]["joint"]==j
        for k,direction in (("minimum_coordinate_m",-math.inf),("maximum_coordinate_m",math.inf)):
            endpoint=r[k]
            assert compute(endpoint)[check]
            assert not compute(math.nextafter(endpoint,direction))[check]
    zero=compute(0.,"z",0.)["payload_com_capacity"]["peak"]
    assert zero["status"]=="feasible" and zero["minimum_coordinate_m"] is None and zero["maximum_coordinate_m"] is None
    rows[-1]["motor_continuous_torque_nm"]=None
    assert compute(0.,"z")["payload_com_capacity"]["continuous_proxy"]["status"]=="unassessed"


def test_zero_slope_cannot_repair_overload_along_tool_roll_axis():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=2.,blocked_output_transfer_factor=1.,motor_torque_rating_nm=1000.,
                   output_torque_rating_nm=1000.,motor_continuous_torque_nm=1000.)
    rows[-1]["output_torque_rating_nm"]=.1
    load=dict(tool_mass_kg=0.,tool_com_m=[0,0,0],payload_kg=1.,payload_com_m=[0,0,.1])
    poses={"extended":[0.]*6}
    r=drive_mount_gravity(rows,masses,poses,static_loads=load,size_payload_com_axis="x")["static_holding"]["payload_com_capacity"]
    assert r["peak"]["status"]=="infeasible" and r["peak"]["constant_overloads"][0]["joint"]==names[-1]
    with pytest.raises(ValueError,match="one axis"):
        drive_mount_gravity(rows,masses,poses,static_loads=load,size_payload_com_axis="xyz")


def test_signed_travel_couples_tool_coordinates_and_reverses_with_direction():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=1.,blocked_output_transfer_factor=1.,motor_torque_rating_nm=1000.,
                   output_torque_rating_nm=1000.,motor_continuous_torque_nm=1000.)
    rows[-1]["output_torque_rating_nm"]=9.80665
    q={"extended":[0.]*6}
    reference=[.05,-.02,.1]
    load=dict(tool_mass_kg=0.,tool_com_m=[0.,0.,0.],payload_kg=2.,payload_com_m=reference)
    def screen(d):
        return drive_mount_gravity(rows,masses,q,static_loads=load,size_payload_com_direction=d)["static_holding"]["payload_com_direction_capacity"]
    for scale in (1.,1e-300,1e300):
        s=screen([0.,3.*scale,4.*scale])
        unit=s["unit_direction_tool"]
        assert unit==pytest.approx([0.,.6,.8])
        r=s["peak"]
        # At zero angles j6 demand is -2*g*(.1 + .8*d).
        assert r["minimum_distance_m"]==pytest.approx(-.75)
        assert r["maximum_distance_m"]==pytest.approx(.5)
        assert r["lower_witnesses"][0]["joint"]==r["upper_witnesses"][0]["joint"]==names[-1]
    reversed_line=screen([0.,-3.,-4.])["peak"]
    assert reversed_line["minimum_distance_m"]==-r["maximum_distance_m"]
    assert reversed_line["maximum_distance_m"]==-r["minimum_distance_m"]
    for delta,passes in ((-.750001,False),(-.749999,True),(.499999,True),(.500001,False)):
        shifted=[v+delta*d for v,d in zip(reference,unit)]
        assert drive_mount_gravity(rows,masses,q,static_loads=dict(load,payload_com_m=shifted))["static_holding"]["all_peak_checks_pass"]==passes
    for invalid in ([0,0,0],[1,2],[math.inf,1,0],[True,0,1]):
        with pytest.raises(ValueError,match="nonzero tool-frame direction"):
            screen(invalid)
    with pytest.raises(ValueError,match="single CoM sizing mode"):
        drive_mount_gravity(rows,masses,q,static_loads=load,size_payload_com_direction=[1,0,0],size_payload_com_axis="x")


def test_fixture_box_intersects_torque_before_rounding_and_keeps_tied_faces():
    from fractions import Fraction
    from projects.manipulator.drive_mount_gravity import _fixture_box_study
    row={("roll","home"):(Fraction(0),Fraction(2),Fraction(1),["gearbox_output"])}
    study=_fixture_box_study([-.25,-.5,0,.25,.5,0],[0,0,0],[.5,1.,0.],{"peak":row})
    r=study["peak"]
    assert (r["minimum_distance_m"],r["maximum_distance_m"])==(-.5,.5)
    assert {w.get("axis",w.get("joint")) for w in r["upper_witnesses"]}=={"x","y","roll"}
    assert {(w["axis"],w["face"]) for w in study["coincident_faces"]}=={("z","minimum"),("z","maximum")}
    outside=_fixture_box_study([0,1,0,1,2,1],[0,0,0],[1,0,0],{"peak":row})
    assert outside["geometry"]["status"]=="infeasible"
    assert outside["peak"]["constant_overloads"]==[dict(criterion="fixture_box",axis="y",face="minimum",coordinate_m=1)]
    point=_fixture_box_study([1,0,0,1,0,0],[0,0,0],[1,0,0],{"peak":row})
    assert point["geometry"]["minimum_distance_m"]==point["geometry"]["maximum_distance_m"]==1.
    assert point["peak"]["status"]=="infeasible"


def test_fixture_option_validates_inputs_and_retains_entire_torque_only_range():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=1000.,
                   output_torque_rating_nm=1000.,motor_continuous_torque_nm=1000.)
    load=dict(tool_mass_kg=0.,tool_com_m=[0.]*3,payload_kg=0.,payload_com_m=[.1,0,0])
    def solve(box,direction=(1,0,0)):
        return drive_mount_gravity(rows,masses,{"home":[0.]*6},static_loads=load,
                                   size_payload_com_direction=direction,payload_com_box_m=box)
    s=solve([.2,0,0,.4,0,0])["static_holding"]["payload_com_direction_capacity"]
    assert s["peak"]["minimum_distance_m"] is None and s["peak"]["maximum_distance_m"] is None
    for k in ("peak","continuous_proxy","geometry"):
        r=s["fixture_box"][k]
        assert r["minimum_distance_m"]==pytest.approx(.1) and r["maximum_distance_m"]==pytest.approx(.3)
    for box in ([0]*5,[1,0,0,0,1,1],[0,0,0,1,1,math.nan]):
        with pytest.raises(ValueError,match="fixture box"):
            solve(box)
    with pytest.raises(ValueError,match="fixture box"):
        solve([0]*6,None)


def test_robust_line_matches_intersection_of_all_eight_placement_corners():
    from itertools import product
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=1000.,
                   output_torque_rating_nm=1000.,motor_continuous_torque_nm=200.)
    rows[-1].update(output_torque_rating_nm=5.,motor_continuous_torque_nm=.8)
    poses={"extended":[0.]*6,"tilted":[.3,.4,-.6,.5,.35,.6]}
    load=dict(tool_mass_kg=.5,tool_com_m=[.03,0,.04],payload_kg=3.,payload_com_m=[.01,.03,.01])
    widths=[.001,.002,.003]
    direction=[.3,.4,-.5]
    def run(center,**kwargs):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(load,payload_com_m=center),
                size_payload_com_direction=direction,**kwargs)["static_holding"]["payload_com_direction_capacity"]
    center=load["payload_com_m"]
    robust=run(center,payload_com_tolerance_m=widths)["placement_tolerance"]
    corners=[run([v+s*t for v,s,t in zip(center,signs,widths)]) for signs in product((-1,1),repeat=3)]
    for mode in ("peak","continuous_proxy"):
        r=robust[mode]
        assert r["status"]=="feasible"
        assert r["minimum_distance_m"]==pytest.approx(max(c[mode]["minimum_distance_m"] for c in corners),abs=1e-13)
        assert r["maximum_distance_m"]==pytest.approx(min(c[mode]["maximum_distance_m"] for c in corners),abs=1e-13)
        assert all(abs(v)==w for v,w in zip(r["upper_witnesses"][0]["offset_tool_m"],widths))
    s=run(center,payload_com_tolerance_m=[0,0,0])
    assert s["placement_tolerance"]["peak"]["maximum_distance_m"]==s["peak"]["maximum_distance_m"]
    box=[-.01,-.01,-.01,.01,.01,.01]
    too_wide=run(center,payload_com_tolerance_m=[.02,0,0],payload_com_box_m=box)
    assert too_wide["placement_tolerance"]["fixture_box"]["peak"]["axes"]==["x"]
    impossible=run(center,payload_com_tolerance_m=[1.,1.,1.])["placement_tolerance"]
    assert impossible["peak"]["status"]=="infeasible"
    for invalid in ([1,-1,0],[0,0,float("inf")],[1,2]):
        with pytest.raises(ValueError,match="half widths"):
            run(center,payload_com_tolerance_m=invalid)


def test_rounded_offset_grip_placement_rejects_overstated_tolerance():
    import json
    from pathlib import Path
    from projects.manipulator.drive_mount_gravity import read_bom

    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    def read(key):
        return json.loads((data / f"offset-grip-{key}.json").read_text())

    fixture = read("fixture")["studies"][0]["fixture"]
    box = fixture["minimum_tool_m"] + fixture["maximum_tool_m"]
    loads = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059])
    for name in ("flex","plus"):
        for radius,expected in ((.0004,True),(.00041,False)):
            result = drive_mount_gravity(read_bom(data/f"offset-grip-{name}-bom.csv"),
                     read(name+"-masses"),read("mount-poses"),static_loads=loads,
                     size_payload_com_direction=[-285,-64,0],payload_com_box_m=box,
                     payload_com_tolerance_m=[radius]*3)
            robust = result["static_holding"]["payload_com_direction_capacity"]["placement_tolerance"]
            q = robust["fixture_box"]["continuous_proxy"]
            assert (q["status"]=="feasible" and q["minimum_distance_m"]<=0<=q["maximum_distance_m"]) == expected


def test_placement_robust_mass_interval_matches_independent_corner_intersection_even_at_zero_input_load():
    from itertools import product
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=100.,
                   output_torque_rating_nm=500.,motor_continuous_torque_nm=80.)
    rows[-1].update(output_torque_rating_nm=4.,motor_continuous_torque_nm=.5)
    reference=[.01,.07,.125]
    widths=[.001,.002,.003]
    load=dict(tool_mass_kg=.3,tool_com_m=[.02,-.01,.02],payload_kg=0.,payload_com_m=reference)
    poses={"straight":[0.]*6,"bent":[.3,.5,-.7,.5,.35,-.6]}
    def evaluate(com,**options):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(load,payload_com_m=com),
                                   size_static_payload=True,**options)["static_holding"]["payload_capacity"]
    robust=evaluate(reference,payload_com_tolerance_m=widths)["placement_tolerance"]
    corners=[evaluate([x+s*t for x,s,t in zip(reference,signs,widths)]) for signs in product((-1,1),repeat=3)]
    for mode in ("peak","continuous_proxy"):
        r=robust[mode]
        assert r["status"]=="feasible" and len(r["per_joint"])==6
        assert r["minimum_payload_kg"]==max(c[mode]["minimum_payload_kg"] for c in corners)
        assert r["maximum_payload_kg"]==pytest.approx(min(c[mode]["maximum_payload_kg"] for c in corners),abs=1e-13)
        w=r["upper_witnesses"][0]
        assert w["placement_torque_support_nm_per_kg"]>0
        assert [abs(t) for t in w["offset_tool_m"]]==widths
    zero=evaluate(reference,payload_com_tolerance_m=[0.]*3)
    assert zero["placement_tolerance"]["peak"]==zero["peak"]
    both=evaluate(reference,payload_com_tolerance_m=widths,size_payload_com_direction=[1,1,0])
    assert both["placement_tolerance"]==robust


def test_fixture_mass_program_uses_worst_offset_on_both_torque_sides():
    import numpy as np
    from scripts.check_offset_mass import best_center

    # The y faces are at 2 and 6 mm. A nominal 3 mm center with ±1 mm
    # error gives a worst arm of 4 mm for either torque sign.
    for sign in (-1,1):
        mass, point = best_center(np.array([sign*2.]), np.array([10.]),np.zeros(1),
                                  np.array([[0.,sign,0.]]),np.array([-1.,2.,-1.]),
                                  np.array([1.,6.,1.]),1.)
        assert mass == pytest.approx(2.)
        assert point == pytest.approx([0.,3.,0.])


def test_separate_fixture_matches_equivalent_fixed_gravity_wrench_in_all_sizing_modes():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=30.,
                   output_torque_rating_nm=100.,motor_continuous_torque_nm=12.)
    rows[-1]["output_torque_rating_nm"]=4.
    poses={"home":[0.]*6,"tilted":[.3,.5,-.7,.5,.35,-.6]}
    load=dict(tool_mass_kg=1.,tool_com_m=[.08,.01,0.],fixture_mass_kg=1.,fixture_com_m=[-.04,0.,.05],
              payload_kg=2.,payload_com_m=[.01,.04,.125])
    equivalent=dict(tool_mass_kg=2.,tool_com_m=[.02,.005,.025],payload_kg=2.,payload_com_m=load["payload_com_m"])
    def run(record,**options):
        return drive_mount_gravity(rows,masses,poses,static_loads=record,size_static_payload=True,
                **options)["static_holding"]
    options=dict(size_payload_com_direction=[0,1,-1],payload_com_box_m=[-.2]*3+[.2]*3,payload_com_tolerance_m=[.001,.002,.003])
    baseline=run(equivalent,**options)
    separate=run(load,**options)
    roll=separate["poses"]["home"]["joints"][names[-1]]["components_nm"]
    assert roll["fixture_nm"]==pytest.approx(-.05*9.80665) and roll["tool_nm"]==0.
    for pose in poses:
        for axis in names:
            assert separate["poses"][pose]["joints"][axis]["signed_holding_nm"]==pytest.approx(
                baseline["poses"][pose]["joints"][axis]["signed_holding_nm"],abs=1e-13)
    for path in (("payload_capacity",),("payload_capacity","placement_tolerance"),("payload_com_direction_capacity",),
                 ("payload_com_direction_capacity","placement_tolerance"),("payload_com_direction_capacity","placement_tolerance","fixture_box")):
        a,b=separate,baseline
        for k in path:
            a,b=a[k],b[k]
        unit="payload_kg" if path[0]=="payload_capacity" else "distance_m"
        for mode in ("peak","continuous_proxy"):
            assert a[mode]["status"]==b[mode]["status"]=="feasible"
            for side in ("minimum_","maximum_"):
                assert a[mode][side+unit]==pytest.approx(b[mode][side+unit],abs=1e-12)
    assert run(load,size_payload_com_axis="z")["payload_com_capacity"]["peak"]["maximum_coordinate_m"]==pytest.approx(
        run(equivalent,size_payload_com_axis="z")["payload_com_capacity"]["peak"]["maximum_coordinate_m"])
    zero=run(dict(equivalent,fixture_mass_kg=0.,fixture_com_m=[1.,0.,1.]))
    assert zero["payload_capacity"]==run(equivalent)["payload_capacity"]
    for bad in (dict(fixture_mass_kg=1.),dict(fixture_com_m=[0.]*3),dict(fixture_mass_kg=-1.,fixture_com_m=[0.]*3),
                dict(fixture_mass_kg=1.,fixture_com_m=[0.,math.nan,0.])):
        with pytest.raises(ValueError):
            run(dict(equivalent,**bad))


def test_solid_fixture_block_matches_direct_mass_and_retains_original_recipe():
    rows,masses,_=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=30.,
                   output_torque_rating_nm=100.,motor_continuous_torque_nm=12.)
    poses={"extended":[0.]*6,"tilted":[.3,.5,-.7,.5,.35,-.6]}
    base=dict(tool_mass_kg=.5,tool_com_m=[.01,0.,0.],payload_kg=2.,payload_com_m=[0.,.02,.05])
    block=dict(dimensions_m=[.1,.05,.02],center_m=[.04,.015,.025],density_kg_m3=2700)
    def run(**fixture):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(base,**fixture),size_static_payload=True,
               size_payload_com_direction=[0,1,-1],payload_com_tolerance_m=[.001,.002,.003])["static_holding"]
    derived=run(fixture_block=block)
    measured=run(fixture_mass_kg=.27,fixture_com_m=block["center_m"])
    assert derived["fixture_block"]==dict(block,volume_m3=.0001,mass_kg=.27)
    assert derived["load"]==dict(base,fixture_block=block)
    for key in ("poses","payload_capacity","payload_com_direction_capacity"):
        assert derived[key]==measured[key]
    for bad in (dict(block,dimensions_m=[.1,.05,0]),dict(block,dimensions_m=[.1,.05]),
                dict(block,density_kg_m3=-1),dict(block,density_kg_m3=True),dict(block,center_m=[0.,math.nan,0.]),
                dict(block,dimensions_m=[1.e200]*3),dict(block,dimensions_m=[1.e-200]*3),dict(block,extra="units")):
        with pytest.raises(ValueError):
            run(fixture_block=bad)
    for extra in ({"fixture_mass_kg":1},{"fixture_com_m":[0,0,0]}):
        with pytest.raises(ValueError,match="either fixture_block"):
            run(fixture_block=block,**extra)


def test_fixture_through_bores_subtract_weight_and_first_moments_from_joint_torque():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    load=dict(tool_mass_kg=0.,tool_com_m=[0.]*3,payload_kg=2.,payload_com_m=[.04,.04,.1])
    stock=dict(dimensions_m=[.1,.05,.02],center_m=[.04,.015,.025],density_kg_m3=2700)
    holes=[dict(center_yz_m=[.027,.028],diameter_m=.01),dict(center_yz_m=[.008,.025],diameter_m=.006)]
    def run(**extra):
        return drive_mount_gravity(rows,masses,{"home":[0.]*6,"tilted":[.2,.4,-.5,.6,.3,.2]},
                                   static_loads=dict(load,**extra),size_static_payload=True)["static_holding"]
    perforated=run(fixture_block=dict(stock,through_holes_x=holes))
    design=perforated["fixture_block"]
    removed=[2700*.1*math.pi*(h["diameter_m"]/2)**2 for h in holes]
    remaining=.27-sum(removed)
    com=[.04]+[(.27*stock["center_m"][i+1]-sum(m*h["center_yz_m"][i] for m,h in zip(removed,holes)))/remaining for i in range(2)]
    assert design["mass_kg"]==pytest.approx(remaining)
    assert design["com_m"]==pytest.approx(com)
    assert perforated["load"]["fixture_block"]["through_holes_x"]==holes
    equivalent=run(fixture_mass_kg=remaining,fixture_com_m=com)
    for pose in ("home","tilted"):
        for axis in names:
            assert perforated["poses"][pose]["joints"][axis]["components_nm"]["fixture_nm"]==pytest.approx(
                equivalent["poses"][pose]["joints"][axis]["components_nm"]["fixture_nm"],abs=1e-13)
    for mode in ("peak","continuous_proxy"):
        assert perforated["payload_capacity"][mode]["maximum_payload_kg"]==pytest.approx(
            equivalent["payload_capacity"][mode]["maximum_payload_kg"])


def test_bores_allow_exact_tangency_and_reject_crossing_or_overlap():
    from projects.manipulator.drive_mount_gravity import _fixture_block
    block=dict(dimensions_m=[1,2,2],center_m=[.5,5.,7.],density_kg_m3=1.)
    def result(holes):
        return _fixture_block(dict(block,through_holes_x=holes))
    def bore(y,z,d):
        return dict(center_yz_m=[y,z],diameter_m=d)
    tangent=[bore(4.5,7,1),bore(5.5,7,1)]
    assert result(tangent)["com_m"]==[.5,5.,7.]
    assert result([])["mass_kg"]==4.
    for invalid in ([bore(4.49999,7,1)], [tangent[0],bore(5.4999,7,1)], [tangent[0]]*2,
                    [bore(5,7,0)],[bore(5,math.inf,1)],[bore(5,7,True)],
                    [dict(center_yz_m=[5],diameter_m=.1)],{"holes":[]}):
        with pytest.raises(ValueError):
            result(invalid)

    with pytest.raises(ValueError,match="numeric range"):
        _fixture_block(dict(block,dimensions_m=[1e200]*3,through_holes_x=[]))


def test_flange_projection_uses_actual_y_height_z_width_and_worst_corner_distance():
    rows,masses,_=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    # Inner half dimensions are 12 and 10 mm. At the closest permitted
    # center the distances to the two inner faces are 1.2 and 1.6 mm.
    block=dict(dimensions_m=[.01,.05,.05],center_m=[0.,0.,0.],density_kg_m3=2700,
               through_holes_x=[dict(center_yz_m=[-.0134,.0119],diameter_m=.0036)])
    load=dict(tool_mass_kg=0.,tool_com_m=[0.]*3,payload_kg=1.,payload_com_m=[0.]*3,
              fixture_block=block,section_overrides_m={"tool_flange":[.032,.028,.004]})
    def run(oversize):
        return drive_mount_gravity(rows,masses,{"home":[0.]*6},static_loads=load,check_fixture_flange=True,
                                   hole_position_tolerance_yz_m=[.0002,.0003],hole_diameter_oversize_m=oversize)["static_holding"]
    out=run(.0004)
    study=out["fixture_flange_projection"]
    worst=study["holes"][0]["worst_case"]
    assert study["nominal_passes"] and not study["passes"]
    assert worst["inner_void_margin_m"]==0
    assert worst["outer_margin_m"]==pytest.approx(-.0002)
    assert worst["void_witness_center_yz_m"]==pytest.approx([-.0132,.0116])
    assert worst["outer_witness_center_yz_m"]==pytest.approx([-.0136,.0122])
    assert study["governing"]["outer_margin_m"]["hole_indices"]==[0]
    assert run(0)["fixture_flange_projection"]["passes"]
    assert run(.000402)["fixture_flange_projection"]["holes"][0]["worst_case"]["inner_void_margin_m"]==pytest.approx(-.000001)


def test_flange_projection_inside_void_validation_and_opt_in():
    from projects.manipulator.drive_mount_gravity import _flange_projection
    section=build_arm().link("tool_flange").genome.section
    hole=dict(center_yz_m=[0.,0.],diameter_m=.002)
    out=_flange_projection(section,[hole,hole],None,None)
    inner=min(section.outer_height_m,section.outer_width_m)/2-section.wall_thickness_m
    assert out["governing"]["inner_void_margin_m"]["minimum_m"]==pytest.approx(-inner-.001)
    assert out["governing"]["inner_void_margin_m"]["hole_indices"]==[0,1]
    assert not out["nominal_passes"] and not out["passes"]
    for holes,t,d in [([],None,None),([hole],[0],0),([hole],[-1,0],0),([hole],None,float("nan"))]:
        with pytest.raises(ValueError):
            _flange_projection(section,holes,t,d)
    with pytest.raises(ValueError,match="require flange projection"):
        drive_mount_gravity([],{}, {},hole_diameter_oversize_m=0)
    with pytest.raises(ValueError,match="requires static loads"):
        drive_mount_gravity([],{}, {},check_fixture_flange=True)


def test_rounded_flange_projection_independent_corners_and_tolerance_extrema():
    from types import SimpleNamespace
    from projects.manipulator.drive_mount_gravity import _flange_projection
    section=SimpleNamespace(outer_height_m=.032,outer_width_m=.032,wall_thickness_m=.004)
    holes=[dict(center_yz_m=[-.014,.010],diameter_m=.003)]
    def project(ro,ri):
        return _flange_projection(section,holes,[.0002,.0002],.0004,ro,ri)
    sharp=project(None,None)
    assert sharp==project(0,0)
    rounded=project(.008,.004)
    row=rounded["holes"][0]["worst_case"]
    assert rounded["nominal_passes"] and not rounded["passes"]
    assert row["outer_margin_m"]==pytest.approx(.008-math.hypot(.0062,.0022)-.0017)
    assert row["inner_void_margin_m"]==pytest.approx(math.hypot(.0058,.0018)-.004-.0017)
    assert project(0,.004)["governing"]["outer_margin_m"]==sharp["governing"]["outer_margin_m"]
    assert project(.008,0)["governing"]["inner_void_margin_m"]==sharp["governing"]["inner_void_margin_m"]


def test_rounded_flange_exact_tangency_circle_and_containment():
    from types import SimpleNamespace
    from projects.manipulator.drive_mount_gravity import _flange_projection
    section=SimpleNamespace(outer_height_m=.032,outer_width_m=.032,wall_thickness_m=.004)
    # Circular annulus. 9/12/15 mm triangle and a 1 mm bore radius.
    holes=[dict(center_yz_m=[.009,.012],diameter_m=.002)]
    tangent=_flange_projection(section,holes,None,None,.016,.012)
    assert tangent["passes"]
    assert tangent["governing"]["outer_margin_m"]["minimum_m"]==0
    assert tangent["governing"]["inner_void_margin_m"]["minimum_m"]==pytest.approx(.002)
    assert not _flange_projection(section,holes,None,.000001,.016,.012)["passes"]
    for ro,ri in ((.016,0),(.017,.012),(0,.013),(-1,0),(0,float("nan"))):
        with pytest.raises(ValueError):
            _flange_projection(section,holes,None,None,ro,ri)


def test_fastener_fit_shared_center_at_exact_boundary_with_independent_positions():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[0,0],diameter_m=.004)]
    # At the adverse centers, the 0.3/0.4 mm offsets produce 0.5 mm
    # separation, split between two different radial allowances of 0.2/0.3 mm.
    spec=dict(shank_diameter_m=.003,plate_min_diameter_m=.0034,flange_min_diameter_m=.0036,
              plate_position_tolerance_yz_m=[.0001,.0001],flange_position_tolerance_yz_m=[.0001,.0002],
              flange_centers_yz_m=[[.0001,-.0001]])
    fit=_fastener_fit(holes,spec)
    witness=fit["holes"][0]["worst_case"]
    assert fit["passes"] and witness["separation_m"]==pytest.approx(.0005)
    assert witness["offset_margin_m"]==0 and witness["radial_headroom_m"]==0
    center=witness["common_shank_center_yz_m"]
    assert math.dist(center,witness["plate_center_yz_m"])==pytest.approx(.0002)
    assert math.dist(center,witness["flange_center_yz_m"])==pytest.approx(.0003)
    bad=_fastener_fit(holes,dict(spec,flange_min_diameter_m=.003599))
    assert bad["nominal_centers_pass"] and not bad["passes"]
    assert bad["holes"][0]["worst_case"]["common_shank_center_yz_m"] is None


def test_fastener_fit_individual_diameter_requirement_exact_fit_and_ordered_pattern():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[0,0],diameter_m=.003),dict(center_yz_m=[.01,.01],diameter_m=.003)]
    spec=dict(shank_diameter_m=.003,plate_min_diameter_m=.003,flange_min_diameter_m=.003,
              plate_position_tolerance_yz_m=[0,0],flange_position_tolerance_yz_m=[0,0],
              flange_centers_yz_m=[[0,0],[.01,.01]])
    fit=_fastener_fit(holes,spec)
    assert fit["passes"] and fit["governing_hole_indices"]==[0,1]
    assert fit["holes"][1]["worst_case"]["common_shank_center_yz_m"]==[.01,.01]
    insufficient=_fastener_fit(holes,dict(spec,plate_min_diameter_m=.0028,flange_min_diameter_m=.005))
    assert not insufficient["passes"] and insufficient["maximum_center_separation_m"] is None
    assert insufficient["minimum_radial_headroom_m"]==pytest.approx(-.0001)
    assert not _fastener_fit(holes,dict(spec,flange_centers_yz_m=list(reversed(spec["flange_centers_yz_m"]))))["passes"]
    for patch in [dict(plate_min_diameter_m=.004),dict(shank_diameter_m=0),dict(flange_centers_yz_m=[]),
                  dict(flange_position_tolerance_yz_m=[0,-.1]),dict(plate_position_tolerance_yz_m=[0,float("inf")])]:
        with pytest.raises(ValueError):
            _fastener_fit(holes,dict(spec,**patch))
    with pytest.raises(ValueError,match="requires static loads"):
        drive_mount_gravity([],{}, {},fastener_fit=spec)


def test_fastener_rotation_checks_interior_antipodal_extremum_and_full_turns():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[.001,0],diameter_m=.006)]
    spec=dict(shank_diameter_m=.001,plate_min_diameter_m=.0029,flange_min_diameter_m=.0029,
              plate_position_tolerance_yz_m=[0,0],flange_position_tolerance_yz_m=[0,0],
              flange_centers_yz_m=[[.001,0]])
    lo,hi=2.,4.
    def fit(interval,**overrides):
        return _fastener_fit(holes,dict(spec,flange_rotation_range_rad=interval,**overrides))
    assert all(fit([a,a])["passes"] for a in (lo,hi))
    for interval in ([lo,hi],[lo,hi+8*math.pi]):
        fit_result=fit(interval)
        worst=fit_result["holes"][0]["worst_case"]
        assert not fit_result["passes"]
        assert worst["flange_rotation_rad"]==pytest.approx(math.pi)
        assert worst["separation_m"]==pytest.approx(.002)
    tangent=fit([lo,hi],plate_min_diameter_m=.003,flange_min_diameter_m=.003)
    assert tangent["passes"] and tangent["minimum_radial_headroom_m"]==0
    assert fit([math.pi,math.pi],plate_min_diameter_m=.003,flange_min_diameter_m=.003)["passes"]
    for interval in ([1,0],[0,float("nan")],[0],None):
        with pytest.raises(ValueError,match="ordered finite angles"):
            fit(interval)


def test_fastener_rotation_keeps_box_errors_fixed_in_tool_coordinates():
    from itertools import product
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    p=(.003,.002)
    f=(.011,.004)
    pe=(.0004,.00005)
    fe=(.0001,.0007)
    spec=dict(shank_diameter_m=.001,plate_min_diameter_m=.02,flange_min_diameter_m=.02,
              plate_position_tolerance_yz_m=pe,flange_position_tolerance_yz_m=fe,
              flange_centers_yz_m=[f],flange_rotation_range_rad=[1.8,4.3])
    holes=[dict(center_yz_m=p,diameter_m=.02)]
    worst=_fastener_fit(holes,spec)["holes"][0]["worst_case"]
    # Replay the continuous solution against independent sampled corners.
    samples=[]
    for i in range(401):
        angle=1.8+2.5*i/400
        c,s=math.cos(angle),math.sin(angle)
        y,z=c*f[0]-s*f[1],s*f[0]+c*f[1]
        for a,b in product((-1,1),repeat=2):
            samples.append(math.hypot(p[0]-y+a*(pe[0]+fe[0]),p[1]-z+b*(pe[1]+fe[1])))
    assert max(samples)<=worst["separation_m"]+1e-16
    assert worst["separation_m"]-max(samples)<3e-8
    assert math.dist(worst["flange_center_yz_m"],worst["plate_center_yz_m"])==pytest.approx(worst["separation_m"])
    fixed=dict(spec,flange_rotation_range_rad=[0,0])
    original={k:v for k,v in spec.items() if k!="flange_rotation_range_rad"}
    assert _fastener_fit(holes,fixed)["minimum_radial_headroom_m"]==_fastener_fit(holes,original)["minimum_radial_headroom_m"]


def test_common_plate_translation_recovers_fixed_pattern_and_reports_incompatible_pairs():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[y,0],diameter_m=.003) for y in [-.01,.01]]
    spec=dict(shank_diameter_m=.0028,plate_min_diameter_m=.003,flange_min_diameter_m=.003,
              plate_position_tolerance_yz_m=[.00005,.00005],flange_position_tolerance_yz_m=[.00005,.00005],
              flange_centers_yz_m=[[-.0097,0],[.0103,0]],plate_translation_bounds_yz_m=[[-.00025,-.0001],[.00025,.0001]])
    fixed=_fastener_fit(holes,spec)
    result=fixed["common_plate_translation"]
    assert not fixed["passes"] and result["passes"]
    assert result["plate_shift_yz_m"]==pytest.approx([.00025,0])
    assert result["minimum_offset_margin_m"]==pytest.approx(.0002-math.hypot(.00015,.0001))
    # Both bores can be recovered alone, but their required shifts oppose.
    opposed=dict(spec,flange_centers_yz_m=[[-.0103,0],[.0103,0]])
    assert all(_fastener_fit([h],dict(spec,flange_centers_yz_m=[f]))["common_plate_translation"]["passes"]
               for h,f in zip(holes,opposed["flange_centers_yz_m"]))
    common=_fastener_fit(holes,opposed)["common_plate_translation"]
    assert not common["passes"] and common["plate_shift_yz_m"]==[0,0]
    for bad in [dict(plate_translation_bounds_yz_m=[[0,1],[0,0]]),dict(plate_translation_bounds_yz_m=None),
                dict(flange_rotation_range_rad=[0,.01])]:
        with pytest.raises(ValueError):
            _fastener_fit(holes,dict(spec,**bad))


def test_common_plate_translation_noncollinear_boundary_and_singleton_box():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[0,0],diameter_m=.012)]*3
    spec=dict(shank_diameter_m=.005,plate_min_diameter_m=.010,flange_min_diameter_m=.010,
              plate_position_tolerance_yz_m=[0,0],flange_position_tolerance_yz_m=[0,0],
              flange_centers_yz_m=[[.005,0],[-.003,.004],[-.003,-.004]],
              plate_translation_bounds_yz_m=[[-.01,-.01],[.01,.01]])
    def run(**patch):
        return _fastener_fit(holes,dict(spec,**patch))["common_plate_translation"]
    assert run()["passes"] and run()["minimum_offset_margin_m"]==0
    assert run()["plate_shift_yz_m"]==[0,0]
    assert not run(flange_min_diameter_m=.009999999999)["passes"]
    assert not run(plate_translation_bounds_yz_m=[[.00001,0],[.00001,0]])["passes"]


def test_fixed_plate_correction_replays_entire_angle_range_with_unchanged_baseline():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[-.014,-.010],diameter_m=.003),dict(center_yz_m=[.014,.010],diameter_m=.003)]
    base=dict(shank_diameter_m=.0028,plate_min_diameter_m=.003,flange_min_diameter_m=.003,
              plate_position_tolerance_yz_m=[.00005]*2,flange_position_tolerance_yz_m=[.00005]*2,
              flange_centers_yz_m=[[-.0137,-.010],[.0143,.010]])
    for degrees,expected in ((.05,True),(.10,False)):
        spec=dict(base,flange_rotation_range_rad=[-math.radians(degrees),math.radians(degrees)])
        result=_fastener_fit(holes,dict(spec,fixed_plate_shift_yz_m=[.00025,0]))
        corrected=result["fixed_plate_correction"]
        assert not result["passes"] and result["holes"]==_fastener_fit(holes,spec)["holes"]
        assert corrected["passes"] is expected
        replay_holes=[dict(holes[0],center_yz_m=[-.01375,-.01]),dict(holes[1],center_yz_m=[.01425,.01])]
        assert corrected["holes"]==_fastener_fit(replay_holes,spec)["holes"]
        assert corrected["plate_shift_yz_m"]==[.00025,0]


def test_fixed_plate_correction_zero_parity_interior_extremum_and_validation():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[0,0],diameter_m=.003)]
    spec=dict(shank_diameter_m=.001,plate_min_diameter_m=.0029,flange_min_diameter_m=.0029,
              plate_position_tolerance_yz_m=[0,0],flange_position_tolerance_yz_m=[0,0],
              flange_centers_yz_m=[[.001,0]],flange_rotation_range_rad=[2.,4.])
    result=_fastener_fit(holes,dict(spec,fixed_plate_shift_yz_m=[.001,0]))
    assert result["passes"] and not result["fixed_plate_correction"]["passes"]
    assert result["fixed_plate_correction"]["holes"][0]["worst_case"]["flange_rotation_rad"]==pytest.approx(math.pi)
    zero=_fastener_fit(holes,dict(spec,fixed_plate_shift_yz_m=[0,0]))
    assert zero["holes"]==zero["fixed_plate_correction"]["holes"]
    for shift in (None,[1],[0,float("inf")]):
        with pytest.raises(ValueError,match="two finite"):
            _fastener_fit(holes,dict(spec,fixed_plate_shift_yz_m=shift))
    with pytest.raises(ValueError,match="exceeds"):
        _fastener_fit(holes,dict(spec,flange_rotation_range_rad=[0,0],plate_translation_bounds_yz_m=[[0,0],[0,0]],
                                 fixed_plate_shift_yz_m=[.001,0]))


def test_plate_footprint_rounded_rectangular_outer_profile_interior_extremum_and_shift():
    from types import SimpleNamespace
    from projects.manipulator.drive_mount_gravity import _plate_footprint
    section=SimpleNamespace(outer_height_m=.008,outer_width_m=.010)
    block=dict(dimensions_m=[.001,.012,.016],center_m=[0,0,0])
    angle=[0.,math.pi/2]
    study=_plate_footprint(section,block,dict(flange_rotation_range_rad=angle,fixed_plate_shift_yz_m=[.0001,0]),.001)
    fixed=study["fixed_plate_correction"]
    assert study["baseline"]["passes"] and study["baseline"]["minimum_margin_m"]==0
    assert not fixed["passes"] and fixed["governing_edges"]==["y_min"]
    assert fixed["minimum_margin_m"]==pytest.approx(-.0001)
    assert fixed["edges"]["y_min"]["flange_rotation_rad"]==pytest.approx(math.atan2(4,3))
    for endpoint in angle:
        assert _plate_footprint(section,block,dict(flange_rotation_range_rad=[endpoint,endpoint],
                                fixed_plate_shift_yz_m=[.0001,0]),.001)["fixed_plate_correction"]["passes"]
    for bad in (.0041,-1,float("nan")):
        with pytest.raises(ValueError,match="outer radius"):
            _plate_footprint(section,block,{},bad)


def test_plate_footprint_through_public_api_stays_independent_of_bore_fit():
    rows,masses,_=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    block=dict(dimensions_m=[.01,.03,.04],center_m=[0,0,0],density_kg_m3=2700,
               through_holes_x=[dict(center_yz_m=[.012,0],diameter_m=.003)])
    load=dict(tool_mass_kg=0.,tool_com_m=[0.]*3,payload_kg=1.,payload_com_m=[0.]*3,
              fixture_block=block,section_overrides_m={"tool_flange":[.032,.032,.004]})
    spec=dict(shank_diameter_m=.002,plate_min_diameter_m=.003,flange_min_diameter_m=.003,
              plate_position_tolerance_yz_m=[0,0],flange_position_tolerance_yz_m=[0,0],flange_centers_yz_m=[[.012,0]])
    study=drive_mount_gravity(rows,masses,{"home":[0.]*6},static_loads=load,fastener_fit=spec,check_plate_footprint=True,
                             flange_outer_radius_m=.016)["static_holding"]["fastener_fit"]
    assert study["passes"] and not study["plate_footprint"]["baseline"]["passes"]
    assert study["plate_footprint"]["baseline"]["minimum_margin_m"]==pytest.approx(-.001)
    with pytest.raises(ValueError,match="requires fastener fit"):
        drive_mount_gravity([],{}, {},check_plate_footprint=True)


def test_head_envelope_diagonal_neighbor_tangency_and_floating_witnesses():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    positions=[[0.,0.],[.0064,.0082]]
    holes=[dict(center_yz_m=p,diameter_m=.003) for p in positions]
    block=dict(dimensions_m=[.01,.05,.05],center_m=[0.,0.,0.])
    head=dict(max_head_diameter_m=.009,plate_max_diameter_m=.004,min_shank_diameter_m=.003)
    spec=dict(shank_diameter_m=.003,plate_min_diameter_m=.003,flange_min_diameter_m=.005,
              plate_position_tolerance_yz_m=[.0002,.0001],flange_position_tolerance_yz_m=[0,0],
              flange_centers_yz_m=positions,head_envelope=head)
    def run(**patch):
        return _fastener_fit(holes,dict(spec,**patch),fixture_block=block)
    report=run()["head_envelope"]
    assert report["passes"] and report["minimum_pair_margin_m"]==0
    assert math.dist(*report["pairs"][0]["head_centers_yz_m"])==pytest.approx(.009)
    bigger=run(head_envelope=dict(head,max_head_diameter_m=.00901))
    assert bigger["passes"] and not bigger["head_envelope"]["passes"]
    assert bigger["head_envelope"]["minimum_pair_margin_m"]==pytest.approx(-.00001)
    coincidence=run(plate_position_tolerance_yz_m=[.02,.02])["head_envelope"]
    assert coincidence["pairs"][0]["head_centers_yz_m"][0]==coincidence["pairs"][0]["head_centers_yz_m"][1]
    assert coincidence["minimum_pair_margin_m"]==pytest.approx(-.009)
    for bad in (dict(head,min_shank_diameter_m=.00301),dict(head,plate_max_diameter_m=.0029),
                dict(head,max_head_diameter_m=0)):
        with pytest.raises(ValueError):
            run(head_envelope=bad)


def test_single_head_edge_boundary_translation_invariance_and_no_neighbor():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[.013,0],diameter_m=.003)]
    block=dict(dimensions_m=[.01,.032,.032],center_m=[0,0,0])
    spec=dict(shank_diameter_m=.0028,plate_min_diameter_m=.003,flange_min_diameter_m=.003,
              flange_centers_yz_m=[[.013,0]],plate_position_tolerance_yz_m=[.00025,0],flange_position_tolerance_yz_m=[0,0],
              head_envelope=dict(max_head_diameter_m=.005,plate_max_diameter_m=.0032,min_shank_diameter_m=.0027))
    envelope=_fastener_fit(holes,spec,fixture_block=block)["head_envelope"]
    assert envelope["passes"] and envelope["minimum_edge_margin_m"]==0
    assert envelope["minimum_pair_margin_m"] is None
    assert _fastener_fit(holes,dict(spec,fixed_plate_shift_yz_m=[.01,0],flange_rotation_range_rad=[-.1,.1]),
                         fixture_block=block)["head_envelope"]==envelope
    wide=dict(spec,head_envelope=dict(spec["head_envelope"],max_head_diameter_m=.0051))
    assert _fastener_fit(holes,wide,fixture_block=block)["head_envelope"]["minimum_edge_margin_m"]==pytest.approx(-.00005)


def test_annular_washers_first_moments_on_each_face_and_holding_replay():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    stock=dict(dimensions_m=[.01,.04,.05],center_m=[.03,-.01,.012],density_kg_m3=2700,
               through_holes_x=[dict(center_yz_m=[-.005,.008],diameter_m=.003),
                                dict(center_yz_m=[-.019,.009],diameter_m=.003)])
    base=dict(tool_mass_kg=0.,tool_com_m=[0.]*3,payload_kg=1.,payload_com_m=[.01,0,0])
    def run(**fixture):
        return drive_mount_gravity(rows,masses,{"home":[0]*6,"bent":[.3,.4,-.6,.5,.1,.1]},
                                   static_loads=dict(base,**fixture))["static_holding"]
    plain=run(fixture_block=stock)["fixture_block"]
    for face,sign in [("+x",1),("-x",-1)]:
        washer=dict(outer_diameter_m=.007,inner_diameter_m=.0034,thickness_m=.001,density_kg_m3=7850,face=face)
        result=run(fixture_block=dict(stock,washers_x=washer))
        design=result["fixture_block"]
        added=2*math.pi*(.007**2-.0034**2)*.001*7850/4
        total=plain["mass_kg"]+added
        hw_center=[.03+sign*.0055,-.012,.0085]
        com=[(added*c+plain["mass_kg"]*p)/total for c,p in zip(hw_center,plain["com_m"])]
        assert design["stock_mass_kg"]==plain["mass_kg"] and design["mass_kg"]==pytest.approx(total)
        assert design["com_m"]==pytest.approx(com)
        assert design["washers_x"]["total_mass_kg"]==pytest.approx(added)
        assert design["washers_x"]["seating_passes"] and design["volume_m3"]==plain["volume_m3"]
        replay=run(fixture_mass_kg=total,fixture_com_m=com)
        for pose in ("home","bent"):
            for axis in names:
                assert result["poses"][pose]["joints"][axis]["components_nm"]["fixture_nm"]==pytest.approx(
                    replay["poses"][pose]["joints"][axis]["components_nm"]["fixture_nm"],abs=1e-13)


def test_washer_seating_edge_pair_aperture_and_invalid_geometry():
    from projects.manipulator.drive_mount_gravity import _fixture_block
    stock=dict(dimensions_m=[.01,.02,.02],center_m=[0,0,0],density_kg_m3=2700,
               through_holes_x=[dict(center_yz_m=[.007,0],diameter_m=.003),dict(center_yz_m=[.001,0],diameter_m=.003)])
    washer=dict(outer_diameter_m=.006,inner_diameter_m=.003,thickness_m=.001,density_kg_m3=7850,face="-x")
    def run(**updates):
        return _fixture_block(dict(stock,washers_x=dict(washer,**updates)))["washers_x"]
    tangent=run()
    assert tangent["seating_passes"] and tangent["minimum_edge_margin_m"]==tangent["minimum_neighbor_margin_m"]==0
    larger=run(outer_diameter_m=.007)
    assert not larger["seating_passes"] and larger["minimum_edge_margin_m"]==pytest.approx(-.0005)
    assert larger["minimum_neighbor_margin_m"]==pytest.approx(-.001)
    overhang=run(inner_diameter_m=.002)
    assert not overhang["seating_passes"] and overhang["holes"][0]["inner_edge_to_bore_margin_m"]==pytest.approx(-.0005)
    for bad in (dict(inner_diameter_m=.006),dict(face="x"),dict(thickness_m=-.1),dict(density_kg_m3=float("nan"))):
        with pytest.raises(ValueError):
            run(**bad)
    with pytest.raises(ValueError,match="at least one"):
        _fixture_block(dict(stock,through_holes_x=[],washers_x=washer))


def test_loose_washer_envelope_two_floats_shared_bore_displacement_and_neighbor_witness():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[.013,0],diameter_m=.003),dict(center_yz_m=[.007,0],diameter_m=.003)]
    block=dict(dimensions_m=[.01,.032,.032],center_m=[0,0,0],washers_x=dict(outer_diameter_m=.006,inner_diameter_m=.0032))
    extrema=dict(plate_max_diameter_m=.0032,min_shank_diameter_m=.0027)
    spec=dict(shank_diameter_m=.0028,plate_min_diameter_m=.003,flange_min_diameter_m=.0032,
              plate_position_tolerance_yz_m=[.00005,.00005],flange_position_tolerance_yz_m=[0,0],
              flange_centers_yz_m=[h["center_yz_m"] for h in holes],washer_seating_envelope=extrema)
    def run(**patch):
        return _fastener_fit(holes,dict(spec,**patch),fixture_block=block)["washer_seating_envelope"]
    out=run()
    assert not out["passes"] and out["maximum_shank_fits"]
    assert out["total_washer_float_m"]==pytest.approx(.0005)
    assert out["minimum_edge_margin_m"]==pytest.approx(-.00055)
    assert out["minimum_pair_margin_m"]==pytest.approx(-.0011)
    assert math.dist(*out["pairs"][0]["washer_centers_yz_m"])-.006==pytest.approx(-.0011)
    assert out["minimum_inner_support_margin_m"]==pytest.approx(-.0005)
    assert run(plate_position_tolerance_yz_m=[0,0])["minimum_inner_support_margin_m"]==out["minimum_inner_support_margin_m"]
    with pytest.raises(ValueError,match="same bore and shank"):
        run(head_envelope=dict(extrema,max_head_diameter_m=.006,plate_max_diameter_m=.0033))


def test_washer_support_zero_slack_single_bore_and_validation():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[0,0],diameter_m=.003)]
    block=dict(dimensions_m=[.01,.02,.02],center_m=[0,0,0],washers_x=dict(outer_diameter_m=.006,inner_diameter_m=.004))
    spec=dict(shank_diameter_m=.003,plate_min_diameter_m=.003,flange_min_diameter_m=.003,
              plate_position_tolerance_yz_m=[0,0],flange_position_tolerance_yz_m=[0,0],
              flange_centers_yz_m=[[0,0]],washer_seating_envelope=dict(plate_max_diameter_m=.003,min_shank_diameter_m=.003))
    fit=_fastener_fit(holes,spec,fixture_block=block)["washer_seating_envelope"]
    assert fit["passes"] and fit["minimum_inner_support_margin_m"]==0 and fit["minimum_pair_margin_m"] is None
    with pytest.raises(ValueError,match="smaller than the minimum shank"):
        _fastener_fit(holes,spec,fixture_block=dict(block,washers_x=dict(outer_diameter_m=.006,inner_diameter_m=.002)))
    with pytest.raises(ValueError,match="requires fixture_block.washers_x"):
        _fastener_fit(holes,spec,fixture_block={})


def test_located_washer_seating_uses_actual_bore_and_preserves_free_result():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[.014,-.01],diameter_m=.003),dict(center_yz_m=[.014,.01],diameter_m=.003)]
    block=dict(dimensions_m=[.01,.1,.036],center_m=[.005,-.032,0],washers_x=dict(outer_diameter_m=.006,inner_diameter_m=.0036))
    limits=dict(plate_max_diameter_m=.0032,min_shank_diameter_m=.0027)
    spec=dict(shank_diameter_m=.0028,plate_min_diameter_m=.003,flange_min_diameter_m=.003,
              plate_position_tolerance_yz_m=[.00005]*2,flange_position_tolerance_yz_m=[.00005]*2,
              flange_centers_yz_m=[h["center_yz_m"] for h in holes])
    def run(extrema,**patch):
        return _fastener_fit(holes,dict(spec,washer_seating_envelope=extrema,**patch),fixture_block=block)["washer_seating_envelope"]
    free=run(limits)
    out=run(dict(limits,max_washer_offset_from_bore_m=.0001))
    for key in free.keys()-{"inputs"}:
        assert out[key]==free[key]
    located=out["located_washer"]
    assert not free["passes"] and located["passes"]
    assert located["minimum_edge_margin_m"]==pytest.approx(.00085)
    assert located["minimum_pair_margin_m"]==pytest.approx(.0137)
    assert located["minimum_inner_support_margin_m"]==pytest.approx(.0001)
    assert located["preserves_plate_flange_passage"] and located["contains_largest_plate_bore"]
    more_error=run(dict(limits,max_washer_offset_from_bore_m=.0001),plate_position_tolerance_yz_m=[.0002]*2)["located_washer"]
    assert more_error["minimum_inner_support_margin_m"]==located["minimum_inner_support_margin_m"]
    assert more_error["minimum_edge_margin_m"]<located["minimum_edge_margin_m"]
    tangent=run(dict(limits,max_washer_offset_from_bore_m=.0002))["located_washer"]
    assert tangent["full_inner_support_passes"] and tangent["minimum_inner_support_margin_m"]==0
    partial=run(dict(limits,max_washer_offset_from_bore_m=.00025))["located_washer"]
    assert partial["preserves_plate_flange_passage"] and not partial["full_inner_support_passes"]
    loose=run(dict(limits,max_washer_offset_from_bore_m=.001))["located_washer"]
    assert loose["effective_washer_offset_m"]==free["total_washer_float_m"]
    assert loose["minimum_inner_support_margin_m"]==free["minimum_inner_support_margin_m"]
    assert not loose["preserves_plate_flange_passage"] and loose["minimum_plate_bore_containment_margin_m"]==pytest.approx(-.0007)
    for invalid in (-1,None,True,float("inf")):
        with pytest.raises(ValueError,match="radial offset"):
            run(dict(limits,max_washer_offset_from_bore_m=invalid))


def test_pocket_washer_fits_support_and_diameter_coupled_sweep():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[.014,z],diameter_m=.003) for z in [-.01,.01]]
    block=dict(dimensions_m=[.01,.1,.036],center_m=[.005,-.032,0],washers_x=dict(outer_diameter_m=.006,inner_diameter_m=.0036))
    base=dict(shank_diameter_m=.0028,plate_min_diameter_m=.003,flange_min_diameter_m=.003,
              plate_position_tolerance_yz_m=[.00005,.00005],flange_position_tolerance_yz_m=[0,0],
              flange_centers_yz_m=[h["center_yz_m"] for h in holes])
    design=dict(pocket_diameter_limits_m=[.00606,.00610],washer_outer_diameter_limits_m=[.00598,.00602],max_pocket_offset_from_bore_m=.00004)
    def run(**patch):
        spec=dict(plate_max_diameter_m=.0032,min_shank_diameter_m=.0027,pocket=dict(design,**patch))
        return _fastener_fit(holes,dict(base,washer_seating_envelope=spec),fixture_block=block)["washer_seating_envelope"]["pocket_washer"]
    result=run()
    assert result["passes"] and result["minimum_radial_fit_margin_m"]==pytest.approx(.00002)
    assert result["maximum_pocket_limited_offset_m"]==pytest.approx(.0001)
    assert result["minimum_inner_support_margin_m"]==pytest.approx(.0001)
    assert result["minimum_edge_margin_m"]==pytest.approx(.00086)
    assert result["minimum_pair_margin_m"]==pytest.approx(.01372)
    assert result["outer_sweep_center_offset_m"]==pytest.approx(.00008)
    wide=run(pocket_diameter_limits_m=[.009,.01])
    assert wide["effective_washer_offset_m"]==pytest.approx(.0007)
    assert not wide["full_inner_support_passes"]
    tangent=run(pocket_diameter_limits_m=[.00602,.00610])
    assert tangent["all_diameters_fit"] and tangent["minimum_radial_fit_margin_m"]==0
    partial=run(pocket_diameter_limits_m=[.0059,.006])
    assert partial["any_diameters_fit"] and not partial["passes"]
    assert partial["outer_sweep_washer_diameter_m"]==.006
    none=run(pocket_diameter_limits_m=[.0051,.0055])
    assert not none["any_diameters_fit"] and not none["passes"] and "edges" not in none
    for bad in (dict(max_pocket_offset_from_bore_m=-1),dict(pocket_diameter_limits_m=[.01,.005]),
                dict(washer_outer_diameter_limits_m=[.0061,.007]),dict(washer_outer_diameter_limits_m=[.0036,.006])):
        with pytest.raises(ValueError):
            run(**bad)


def test_pocket_id_limits_replay_support_passage_and_edge_at_correct_id():
    from projects.manipulator.drive_mount_gravity import _fastener_fit
    holes=[dict(center_yz_m=[.014,z],diameter_m=.003) for z in [-.01,.01]]
    block=dict(dimensions_m=[.01,.1,.036],center_m=[.005,-.032,0])
    spec=dict(shank_diameter_m=.0028,plate_min_diameter_m=.003,flange_min_diameter_m=.003,
              plate_position_tolerance_yz_m=[.00005]*2,flange_position_tolerance_yz_m=[0,0],
              flange_centers_yz_m=[h["center_yz_m"] for h in holes])
    pocket=dict(pocket_diameter_limits_m=[.00606,.00610],washer_outer_diameter_limits_m=[.00598,.00602],
                max_pocket_offset_from_bore_m=.00004)
    def run(nominal=.0036,**overrides):
        limits=dict(plate_max_diameter_m=.0032,min_shank_diameter_m=.0027,pocket=dict(pocket,**overrides))
        fixture=dict(block,washers_x=dict(outer_diameter_m=.006,inner_diameter_m=nominal))
        return _fastener_fit(holes,dict(spec,washer_seating_envelope=limits),fixture_block=fixture)["washer_seating_envelope"]["pocket_washer"]
    assert run()==run(washer_inner_diameter_limits_m=[.0036,.0036])
    ranged=run(washer_inner_diameter_limits_m=[.0035,.0037])
    assert ranged["passes"] and ranged["minimum_inner_support_margin_m"]==pytest.approx(.00005)
    assert ranged["minimum_plate_bore_containment_margin_m"]==pytest.approx(.00015)
    assert ranged["maximum_shank_radial_margin_m"]==pytest.approx(.00035)
    # Loosen the pocket so that ID-dependent shank float controls outer sweep.
    loose=dict(pocket_diameter_limits_m=[.009,.010])
    ranged=run(washer_inner_diameter_limits_m=[.0035,.0037],**loose)
    lower=run(.0035,**loose)
    upper=run(.0037,**loose)
    assert ranged["minimum_inner_support_margin_m"]==lower["minimum_inner_support_margin_m"]
    assert ranged["minimum_edge_margin_m"]==upper["minimum_edge_margin_m"]<lower["minimum_edge_margin_m"]
    assert ranged["minimum_pair_margin_m"]==upper["minimum_pair_margin_m"]
    assert ranged["support_center_offset_m"]<ranged["outer_sweep_center_offset_m"]
    undersized=run(washer_inner_diameter_limits_m=[.0026,.0037])
    assert not undersized["passes"] and not undersized["minimum_shank_fits_all_washer_ids"]
    assert undersized["support_washer_inner_diameter_m"]==.0027
    assert undersized["passage_washer_inner_diameter_m"]==.0026
    for bad in ([],[.004,.005],[.0037,.0035],[.0036,.00598],[0,.0037]):
        with pytest.raises(ValueError):
            run(washer_inner_diameter_limits_m=bad)


def test_pocket_axial_floor_projection_and_boundary():
    from projects.manipulator.drive_mount_gravity import _pocket_axial
    block=dict(dimensions_m=[.0099,.05,.05],washers_x=dict(thickness_m=.0008))
    spec=dict(pocket_depth_limits_m=[.00048,.00055],washer_thickness_limits_m=[.00076,.00084])
    def run(**patch):
        return _pocket_axial(block,dict(spec,**patch))
    assert run()["floor_margin_m"] is None and run()["projection_margin_m"] is None
    out=run(min_remaining_floor_m=.00935,min_washer_projection_m=.00021)
    assert out["passes"] and out["projection_margin_m"]==out["floor_margin_m"]==0
    assert out["maximum_washer_projection_m"]==.00036
    assert not run(min_remaining_floor_m=.0093500001)["passes"]
    assert not run(min_washer_projection_m=.0002100001)["passes"]
    recessed=run(pocket_depth_limits_m=[.001,.0012],min_washer_projection_m=-.00044)
    assert recessed["passes"] and recessed["minimum_washer_projection_m"]==-.00044
    for patch in [dict(washer_thickness_limits_m=[0,.001]),dict(washer_thickness_limits_m=[.001,.002]),
                  dict(pocket_depth_limits_m=[.002,.001]),dict(min_remaining_floor_m=-.0001),dict(min_washer_projection_m=float("inf"))]:
        with pytest.raises(ValueError):
            run(**patch)
    assert not run(pocket_depth_limits_m=[.0099,.0099],min_remaining_floor_m=0)["floor_present_at_all_limits"]
    assert not run(pocket_depth_limits_m=[0,.0005])["passes"]


def test_axial_rejection_preserves_radial_pass_and_unmodified_washer_mass():
    from projects.manipulator.drive_mount_gravity import _fastener_fit,_fixture_block
    holes=[dict(center_yz_m=[0,0],diameter_m=.003)]
    block=_fixture_block(dict(dimensions_m=[.01,.02,.02],center_m=[0,0,0],density_kg_m3=2700,through_holes_x=holes,
                              washers_x=dict(outer_diameter_m=.006,inner_diameter_m=.0036,thickness_m=.0008,density_kg_m3=7850,face="-x")))
    pocket=dict(pocket_diameter_limits_m=[.006,.006],washer_outer_diameter_limits_m=[.006,.006],max_pocket_offset_from_bore_m=0)
    spec=dict(shank_diameter_m=.0028,plate_min_diameter_m=.003,flange_min_diameter_m=.003,
              plate_position_tolerance_yz_m=[0,0],flange_position_tolerance_yz_m=[0,0],flange_centers_yz_m=[[0,0]])
    def run(**patch):
        limits=dict(plate_max_diameter_m=.0032,min_shank_diameter_m=.0027,pocket=dict(pocket,**patch))
        return _fastener_fit(holes,dict(spec,washer_seating_envelope=limits),fixture_block=block)["washer_seating_envelope"]["pocket_washer"]
    mass=block["mass_kg"]
    assert run()["passes"]
    result=run(axial=dict(pocket_depth_limits_m=[.0006,.0007],washer_thickness_limits_m=[.0008,.0008],min_washer_projection_m=.0002))
    assert result["radial_passes"] and not result["passes"]
    assert result["axial"]["projection_margin_m"]==-.0001 and block["mass_kg"]==mass


def test_axial_plate_thickness_limits_match_all_eight_corner_replays():
    from itertools import product
    from projects.manipulator.drive_mount_gravity import _pocket_axial
    block=dict(dimensions_m=[.0099,.05,.05],washers_x=dict(thickness_m=.0008))
    inputs=dict(pocket_depth_limits_m=[.00048,.00055],washer_thickness_limits_m=[.00076,.00084],
                min_remaining_floor_m=.00930,min_washer_projection_m=.0002)
    fixed=_pocket_axial(block,inputs)
    zero=_pocket_axial(block,dict(inputs,plate_thickness_limits_m=[.0099]*2))
    assert all(zero[key]==value for key,value in fixed.items() if key!="inputs")
    limits=[.0098,.010]
    result=_pocket_axial(block,dict(inputs,plate_thickness_limits_m=limits))
    corners=list(product(limits,inputs["pocket_depth_limits_m"],inputs["washer_thickness_limits_m"]))
    assert result["minimum_remaining_floor_m"]==pytest.approx(min(p-d for p,d,t in corners))
    assert result["maximum_remaining_floor_m"]==pytest.approx(max(p-d for p,d,t in corners))
    assert result["rear_datum_to_washer_top_min_m"]==pytest.approx(min(p-d+t for p,d,t in corners))
    assert result["rear_datum_to_washer_top_max_m"]==pytest.approx(max(p-d+t for p,d,t in corners))
    assert result["minimum_washer_projection_m"]==fixed["minimum_washer_projection_m"]
    assert not result["passes"] and result["floor_margin_m"]==pytest.approx(-.00005)
    assert _pocket_axial(block,dict(inputs,plate_thickness_limits_m=limits,min_remaining_floor_m=.00925))["passes"]
    for invalid in ([0,.01],[.00991,.01],[.0098,.00989],[.01,.0098],[.0098,float("inf")]):
        with pytest.raises(ValueError):
            _pocket_axial(block,dict(inputs,plate_thickness_limits_m=invalid))


def test_blind_bolt_governing_stack_corners_distinct_bottom_and_engagement():
    from projects.manipulator.drive_mount_gravity import _pocket_axial
    block=dict(dimensions_m=[.0099,.05,.05],washers_x=dict(thickness_m=.0008))
    axial=dict(pocket_depth_limits_m=[.00048,.00055],washer_thickness_limits_m=[.00076,.00084],
               plate_thickness_limits_m=[.0098,.0100])
    bolt=dict(underhead_length_limits_m=[.0159,.0161],usable_thread_start_m=.0005,usable_thread_end_m=.0058,
              blind_hole_depth_m=.0065,min_engagement_m=.00464,min_bottom_clearance_m=.00041,tip_thread_runout_m=.0004)
    def run(**changes): return _pocket_axial(block,dict(axial,bolt=dict(bolt,**changes)))
    hit=run()
    assert hit["passes"] and hit["bolt"]["engagement_margin_m"]==hit["bolt"]["bottom_clearance_margin_m"]==0
    assert hit["bolt"]["min_tip_reach_m"]==.00554 and hit["bolt"]["max_tip_reach_m"]==.00609
    assert hit["bolt"]["maximum_engagement_m"]==.00519
    bottom=run(blind_hole_depth_m=.006)
    assert bottom["stack_geometry_passes"] and not bottom["passes"] and bottom["bolt"]["engagement_passes"]
    assert bottom["bolt"]["minimum_bottom_clearance_m"]==-.00009
    short=run(underhead_length_limits_m=[.007,.008])
    assert not short["passes"] and short["bolt"]["maximum_engagement_m"]==0 and short["bolt"]["bottom_clearance_passes"]
    capped=run(usable_thread_end_m=.004,tip_thread_runout_m=0,min_engagement_m=.0035)
    assert capped["bolt"]["minimum_engagement_m"]==capped["bolt"]["maximum_engagement_m"]==.0035
    invalid=_pocket_axial(block,dict(axial,pocket_depth_limits_m=[.010,.012],bolt=bolt))
    assert not invalid["bolt"]["assessed"] and not invalid["passes"]
    for patch in (dict(underhead_length_limits_m=[.016,.015]),dict(tip_thread_runout_m=.016),
                  dict(usable_thread_end_m=.0066),dict(usable_thread_start_m=.0058),dict(min_bottom_clearance_m=-.001)):
        with pytest.raises(ValueError):
            run(**patch)


def test_tapped_member_limits_inverse_length_and_endpoint_replay():
    from projects.manipulator.drive_mount_gravity import _pocket_axial
    block=dict(dimensions_m=[.0099,.05,.05],washers_x=dict(thickness_m=.0008))
    axial=dict(plate_thickness_limits_m=[.0098,.010],washer_thickness_limits_m=[.00076,.00084],
               pocket_depth_limits_m=[.00048,.00055])
    bolt=dict(underhead_length_limits_m=[.0159,.0161],usable_thread_start_limits_m=[.00045,.00055],
              usable_thread_end_limits_m=[.0057,.0059],blind_hole_depth_limits_m=[.0064,.0066],
              min_engagement_m=.0045,min_bottom_clearance_m=.0004,tip_thread_runout_m=.0004)
    def run(**patch): return _pocket_axial(block,dict(axial,bolt=dict(bolt,**patch)))["bolt"]
    out=run()
    assert out["sizing_status"]=="feasible" and not out["passes"] and out["engagement_passes"]
    assert out["minimum_engagement_m"]==.00459 and out["minimum_bottom_clearance_m"]==.00031
    assert out["feasible_underhead_length_range_m"]==[.01581,.01601]
    replay=run(underhead_length_limits_m=out["feasible_underhead_length_range_m"])
    assert replay["passes"] and replay["engagement_margin_m"]==replay["bottom_clearance_margin_m"]==0
    assert not run(underhead_length_limits_m=[.0158099999,.01601])["engagement_passes"]
    assert not run(underhead_length_limits_m=[.01581,.0160100001])["bottom_clearance_passes"]
    assert run(min_engagement_m=.006)["sizing_status"]=="insufficient_usable_thread"
    assert run(min_bottom_clearance_m=.005)["sizing_status"]=="no_length_meets_both_limits"
    no_engagement=run(min_engagement_m=0,tip_thread_runout_m=0)
    assert no_engagement["feasible_underhead_length_range_m"][0]==0 and not no_engagement["minimum_length_inclusive"]
    for patch in (dict(usable_thread_start_m=.001),dict(usable_thread_end_limits_m=[.0057,.0065]),
                  dict(usable_thread_start_limits_m=[.0005,.0057]),dict(blind_hole_depth_limits_m=[.007,.006])):
        with pytest.raises(ValueError):
            run(**patch)


def test_tapped_member_rear_wall_independent_drill_point_limits_and_deeper_cut_replay():
    from fractions import Fraction
    from projects.manipulator.drive_mount_gravity import _blind_bolt
    wall=dict(member_thickness_limits_m=[.0091,.0093],drill_point_extension_limits_m=[.0008,.0009],min_remaining_wall_m=.0015)
    spec=dict(underhead_length_limits_m=[.0159,.0161],usable_thread_start_limits_m=[.00045,.00055],
              usable_thread_end_limits_m=[.0057,.0059],blind_hole_depth_limits_m=[.0064,.0066],
              min_engagement_m=.0045,min_bottom_clearance_m=.0004,tip_thread_runout_m=.0004,rear_wall=wall)
    def run(**patch):
        return _blind_bolt(dict(spec,**patch),Fraction("0.01001"),Fraction("0.01036"),True)
    original=run()
    rear=original["rear_wall"]
    assert rear["minimum_remaining_wall_m"]==.0016 and rear["maximum_remaining_wall_m"]==.0021
    assert rear["depth_increase_range_m"]==[.00009,.0001] and not original["passes"]
    for deeper in rear["depth_increase_range_m"]:
        shifted=[float(Fraction(str(v))+Fraction(str(deeper))) for v in spec["blind_hole_depth_limits_m"]]
        assert run(blind_hole_depth_limits_m=shifted)["passes"]
    assert not run(blind_hole_depth_limits_m=[.006489,.006689])["bottom_clearance_passes"]
    cut_too_deep=run(blind_hole_depth_limits_m=[.006501,.006701])
    assert cut_too_deep["bolt_only_passes"] and not cut_too_deep["passes"]
    assert cut_too_deep["sizing_status"]=="insufficient_rear_wall" and cut_too_deep["feasible_underhead_length_range_m"] is None
    assert cut_too_deep["rear_wall"]["depth_increase_range_m"] is None
    thread_limited=run(min_engagement_m=.006)["rear_wall"]
    assert thread_limited["depth_change_can_meet_bottom_and_wall"] and not thread_limited["depth_change_can_meet_bolt_and_wall"]
    no_wall=run(rear_wall=dict(wall,min_remaining_wall_m=0,member_thickness_limits_m=[.0075,.009]))
    assert no_wall["rear_wall"]["wall_margin_m"]==0 and not no_wall["rear_wall"]["passes"]
    for patch in (dict(member_thickness_limits_m=[0,.009]),dict(drill_point_extension_limits_m=[.002,0]),dict(min_remaining_wall_m=-.001)):
        with pytest.raises(ValueError):
            run(rear_wall=dict(wall,**patch))


def test_individual_bolt_gravity_and_pocket_corrected_fixture_capacity_replay():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    poses={"extended":[0]*6,"bent":[.1,.5,-.7,.4,.3,-.1]}
    base=dict(tool_mass_kg=.2,tool_com_m=[.01,0,0],payload_kg=1.,payload_com_m=[.025,.04,0])
    bolts=[dict(name="left",mass_kg=.025,com_m=[.004,.03,.022]),dict(name="right",mass_kg=.075,com_m=[-.008,-.02,0])]
    fixture=dict(fixture_mass_kg=.4,fixture_com_m=[.02,.004,-.018])
    def run(**attachments):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(base,**attachments),size_static_payload=True,
                                   size_payload_com_direction=[1,-2,0],payload_com_tolerance_m=[.001]*3)["static_holding"]
    main=run(**fixture,bolt_hardware=bolts)
    standalone=run(**fixture)
    com=[(.4*x+sum(b["mass_kg"]*b["com_m"][k] for b in bolts))/.5 for k,x in enumerate(fixture["fixture_com_m"])]
    equivalent=run(fixture_mass_kg=.5,fixture_com_m=com)
    assert main["bolt_hardware"]["total_mass_kg"]==pytest.approx(.1)
    assert main["bolt_hardware"]["com_m"]==pytest.approx([-.005,-.0075,.0055])
    for pose in poses:
        for axis in names:
            row=main["poses"][pose]["joints"][axis]
            assert row["components_nm"]["fixture_nm"]==standalone["poses"][pose]["joints"][axis]["components_nm"]["fixture_nm"]
            parts=main["poses"][pose]["bolt_holding_nm"]
            assert row["components_nm"]["bolts_nm"]==pytest.approx(parts["left"][axis]+parts["right"][axis])
            assert row["signed_holding_nm"]==pytest.approx(equivalent["poses"][pose]["joints"][axis]["signed_holding_nm"])
    for kind,field in [("payload_capacity","maximum_payload_kg"),("payload_com_direction_capacity","maximum_distance_m")]:
        for mode in ("peak","continuous_proxy"):
            assert main[kind][mode][field]==pytest.approx(equivalent[kind][mode][field])
    assert main["load"]["bolt_hardware"]==bolts


def test_bolt_list_validation_and_empty_list():
    from projects.manipulator.drive_mount_gravity import _bolt_hardware
    bolt=dict(name="A",mass_kg=.01,com_m=[0,.01,0])
    assert _bolt_hardware([])==dict(items=[],count=0,total_mass_kg=0,com_m=None)
    for bad in (None,[bolt,bolt],[dict(bolt,name=" ")],[dict(bolt,mass_kg=0)],
                [dict(bolt,com_m=[0,float("inf"),0])],[dict(bolt,com_m=[0,0])],[dict(bolt,axis="x")]):
        with pytest.raises(ValueError):
            _bolt_hardware(bad)


def test_tool_fixed_cable_integrates_segment_weights_and_pose_capacity():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    base=dict(tool_mass_kg=0.,tool_com_m=[0]*3,payload_kg=1.,payload_com_m=[.08,.01,-.01])
    pts=[[0,0,0],[.03,.04,0],[.03,.04,.10]]
    routes=[dict(name="power",linear_density_kg_m=.2,points_m=pts),
            dict(name="data",linear_density_kg_m=.1,points_m=[[.10,0,0],[0,0,0]])]
    def run(**extra):
        return drive_mount_gravity(rows,masses,{"home":[0]*6,"bent":[.2,.4,-.3,.6,.2,.8]},
                                   static_loads=dict(base,**extra),size_static_payload=True)["static_holding"]
    result=run(cable_routes=routes)
    cables=result["cable_routes"]
    assert cables["total_mass_kg"]==pytest.approx(.04) and cables["total_length_m"]==pytest.approx(.25)
    assert cables["items"][0]["mass_kg"]==pytest.approx(.03)
    assert cables["items"][0]["com_m"]==pytest.approx([.025,1/30,1/30])
    points=[dict(name="A",mass_kg=.01,com_m=[.015,.02,0]),dict(name="B",mass_kg=.02,com_m=[.03,.04,.05]),
            dict(name="C",mass_kg=.01,com_m=[.05,0,0])]
    replay=run(bolt_hardware=points)
    for pose in result["poses"]:
        target=result["poses"][pose]
        for axis in names:
            a,b,c=[replay["poses"][pose]["bolt_holding_nm"][k][axis] for k in "ABC"]
            assert target["cable_holding_nm"]["power"][axis]==pytest.approx(a+b,abs=1e-14)
            assert target["cable_holding_nm"]["data"][axis]==pytest.approx(c,abs=1e-14)
            assert target["joints"][axis]["components_nm"]["cables_nm"]==pytest.approx(a+b+c,abs=1e-14)
    for mode in ("peak","continuous_proxy"):
        assert result["payload_capacity"][mode]["maximum_payload_kg"]==pytest.approx(replay["payload_capacity"][mode]["maximum_payload_kg"])


def test_cable_route_segmentation_invariance_and_invalid_inputs():
    from projects.manipulator.drive_mount_gravity import _cable_routes
    route=dict(name="signal",linear_density_kg_m=.15,points_m=[[0,0,0],[0,.3,0]])
    original=_cable_routes([route])
    split=_cable_routes([dict(route,points_m=[[0,0,0],[0,.15,0],[0,.3,0]])])
    assert split["com_m"]==pytest.approx(original["com_m"]) and split["total_mass_kg"]==pytest.approx(original["total_mass_kg"])
    assert _cable_routes([])["com_m"] is None
    for invalid in (None,[route,route],[dict(route,linear_density_kg_m=0)],[dict(route,points_m=[[0,0,0]])],
                    [dict(route,points_m=[[0,0,0],[0,0,0]])],[dict(route,points_m=[[0,0,0],[0,float("inf"),0]])]):
        with pytest.raises(ValueError):
            _cable_routes(invalid)


def test_oblique_cable_box_clearance_at_interior_edge_vs_endpoints():
    from projects.manipulator.drive_mount_gravity import _cable_clearance,_cable_routes
    routes=_cable_routes([dict(name="sensor",linear_density_kg_m=.1,points_m=[[.02,.05,0],[.06,.02,0]])])
    spec=dict(routes={"sensor":dict(radius_m=.003,min_clearance_m=.035)},
              obstacles=[dict(name="box",center_m=[0,0,0],dimensions_m=[.02]*3)])
    out=_cable_clearance(routes,spec)
    row=out["governing_pair"]
    assert out["passes"] and row["margin_m"]==0
    assert row["segment_fraction"]==pytest.approx(8/25)
    assert row["centerline_point_m"]==pytest.approx([.0328,.0404,0])
    assert row["box_point_m"]==[.01,.01,0]
    assert math.dist(row["centerline_point_m"],row["box_point_m"])==pytest.approx(.038)
    assert not _cable_clearance(routes,dict(spec,routes={"sensor":dict(radius_m=.003,min_clearance_m=.0350001)}))["passes"]
    routes["items"][0]["points_m"]=[[.02,.05,.02],[.06,.02,.02]]
    corner=_cable_clearance(routes,spec)["governing_pair"]
    assert corner["box_point_m"]==[.01,.01,.01]
    assert corner["centerline_distance_m"]==pytest.approx(math.hypot(.038,.01))


def test_cable_polyline_box_crossing_and_validation():
    from projects.manipulator.drive_mount_gravity import _cable_clearance,_cable_routes
    routes=_cable_routes([dict(name="s",linear_density_kg_m=1,points_m=[[2,2,0],[2,0,0],[-2,0,0]])])
    box=dict(name="box",center_m=[0,0,0],dimensions_m=[1,1,1])
    spec=dict(routes={"s":dict(radius_m=.02,min_clearance_m=0)},obstacles=[box])
    hit=_cable_clearance(routes,spec)["governing_pair"]
    assert not hit["passes"] and hit["segment_index"]==1 and hit["segment_fraction"]==.375
    assert hit["surface_clearance_m"]==-.02 and hit["centerline_point_m"]==hit["box_point_m"]
    for patch in (dict(routes={"bad":{}}),dict(routes={"s":dict(radius_m=0,min_clearance_m=0)}),
                  dict(obstacles=[]),dict(obstacles=[box,box]),dict(obstacles=[dict(box,dimensions_m=[0,2,2])])):
        with pytest.raises(ValueError):
            _cable_clearance(routes,dict(spec,**patch))


def test_quarter_bend_analytic_length_centroid_and_shared_trim_budget():
    from projects.manipulator.drive_mount_gravity import _cable_routes
    route=dict(name="s",linear_density_kg_m=.08,points_m=[[0,0,0],[.08,0,0],[.08,.03,0]],bend_radii_m=[.01])
    result=_cable_routes([route])
    straight,arc,last=result["items"][0]["segments"]
    assert [p["length_m"] for p in (straight,arc,last)]==pytest.approx([.07,.01*math.pi/2,.02])
    expected=[.07+.02/math.pi,.01-.02/math.pi,0]
    assert arc["com_m"]==pytest.approx(expected)
    assert result["total_mass_kg"]==pytest.approx(.08*(.09+.01*math.pi/2))
    rotated=dict(route,points_m=[[0,0,0],[0,.08,0],[0,.08,-.03]])
    assert _cable_routes([rotated])["com_m"]==pytest.approx([0,result["com_m"][0],-result["com_m"][1]])
    zig=dict(route,points_m=[[0,0,0],[.02,0,0],[.02,.01,0],[.04,.01,0]])
    assert len(_cable_routes([dict(zig,bend_radii_m=[.005,.005])])["items"][0]["segments"])==4
    for bad in [dict(zig,bend_radii_m=[.006,.005]),dict(route,bend_radii_m=[-.01]),dict(route,bend_radii_m=[]),
                dict(route,points_m=[[0,0,0],[.08,0,0],[0,0,0]])]:
        with pytest.raises(ValueError):
            _cable_routes([bad])


def test_rounded_arc_box_clearance_controls_actual_arc_and_removed_corner():
    from projects.manipulator.drive_mount_gravity import _cable_routes,_cable_clearance
    route=dict(name="s",linear_density_kg_m=.08,points_m=[[0,0,0],[.08,0,0],[.08,.03,0]],bend_radii_m=[.01])
    study=_cable_routes([route])
    def check(c,size=.00002,target=.001):
        return _cable_clearance(study,dict(routes={"s":dict(radius_m=.0001,min_clearance_m=target)},
                                          obstacles=[dict(name="b",center_m=c,dimensions_m=[size]*3)]))["governing_pair"]
    assert check([.08,0,0])["status"]=="clear"
    angle=.7
    crossing=[.07+.01*math.sin(angle),.01-.01*math.cos(angle),0]
    hit=check(crossing)
    assert hit["status"]=="violation" and hit["piece_index"]==1
    # Clip a single close arc using an independent dense point scan.
    c=[.082,-.002,.001]
    row=check(c)
    samples=[]
    for i in range(501):
        t=math.pi/2*i/500
        p=[.07+.01*math.sin(t),.01-.01*math.cos(t),0]
        samples.append(math.hypot(*(max(0,abs(v-w)-.00001) for v,w in zip(p,c))))
    assert row["centerline_distance_lower_m"]<=min(samples)
    assert abs(row["centerline_distance_upper_m"]-min(samples))<1e-6


def test_cable_installation_shift_finds_interior_violation_and_replays_physical_box():
    from projects.manipulator.drive_mount_gravity import _cable_routes,_cable_clearance
    route=dict(name="a",linear_density_kg_m=.1,points_m=[[-1,0,0],[1,0,0]])
    box=dict(name="clamp",center_m=[.2,.05,0],dimensions_m=[.02]*3)
    def run(bounds,points=None):
        routes=_cable_routes([dict(route,points_m=points or route["points_m"])])
        limits=dict(radius_m=.003,min_clearance_m=.001)
        if bounds is not None: limits["translation_limits_m"]=bounds
        return _cable_clearance(routes,dict(routes={"a":limits},obstacles=[box]))
    for y in (-.2,.2):
        assert run([[0,y,0],[0,y,0]])["passes"]
    study=run([[0,-.2,0],[0,.2,0]])
    robust=study["governing_installed_pair"]
    assert study["nominal_passes"] and not study["installation_passes"]
    assert robust["translation_witness_m"][1]==pytest.approx(.04)
    assert robust["centerline_point_m"]==pytest.approx(robust["box_point_m"])
    shifted=[[a+t for a,t in zip(p,robust["translation_witness_m"])] for p in route["points_m"]]
    assert run(None,shifted)["governing_pair"]["surface_clearance_m"]==robust["surface_clearance_m"]
    zero=run([[0]*3,[0]*3])
    assert zero["passes"] and zero["governing_installed_pair"]["margin_m"]==zero["governing_pair"]["margin_m"]
    for bad in (None,[0,1],[[0,0,0],[0,-1,0]],[[0,0,0],[0,0,float("inf")]]):
        if bad is not None:
            with pytest.raises(ValueError): run(bad)


def test_rounded_cable_installation_expanded_box_recovers_true_arc_witness():
    from projects.manipulator.drive_mount_gravity import _cable_routes,_cable_clearance
    route=dict(name="s",linear_density_kg_m=.1,points_m=[[0,0,0],[.08,0,0],[.08,.03,0]],bend_radii_m=[.01])
    center=[.07+.01/math.sqrt(2),.01-.01/math.sqrt(2),.003]
    box=dict(name="b",center_m=center,dimensions_m=[.0002]*3)
    limits=dict(radius_m=.001,min_clearance_m=.001,translation_limits_m=[[0,0,0],[0,0,.0015]])
    study=_cable_clearance(_cable_routes([route]),dict(routes={"s":limits},obstacles=[box]))
    hit=study["governing_installed_pair"]
    assert study["nominal_passes"] and not study["passes"] and hit["status"]=="violation" and hit["piece_index"]==1
    assert hit["translation_witness_m"]==pytest.approx([0,0,.0015])
    assert hit["box_point_m"][2]==pytest.approx(.0029)
    assert math.dist(hit["centerline_point_m"],hit["box_point_m"])<=hit["centerline_distance_upper_m"]


def test_end_connectors_use_inward_tangent_trimmed_collinear_lead_and_rigid_shift():
    from projects.manipulator.drive_mount_gravity import _cable_routes,_cable_clearance
    cable=dict(name="s",linear_density_kg_m=.1,points_m=[[0,0,0],[.04,0,0],[.08,0,0],[.08,.03,0]],bend_radii_m=[0,.01])
    start=dict(axis_tool=[2,0,0],max_angle_rad=0,min_straight_lead_m=.07,connector_point_m=[0,0,0],max_displacement_m=.005)
    end=dict(axis_tool=[0,-1,0],max_angle_rad=0,min_straight_lead_m=.02)
    def run(s=start,e=end,translation=None):
        spec=dict(endpoints={"start":s,"end":e})
        if translation is not None: spec["translation_limits_m"]=translation
        return _cable_clearance(_cable_routes([cable]),dict(routes={"s":spec},obstacles=[]))
    exact=run(translation=[[-.003,0,0],[.001,.004,0]])
    assert exact["passes"] and exact["nominal_passes"]
    first,last=exact["endpoints"]
    assert [first["straight_lead_m"],last["straight_lead_m"]]==pytest.approx([.07,.02])
    assert first["lead_margin_m"]==last["lead_margin_m"]==0
    assert first["installation"]["displacement_m"]==.005 and first["installation"]["translation_witness_m"]==[-.003,.004,0]
    assert not run(s=dict(start,min_straight_lead_m=.07001))["passes"]
    assert not run(e=dict(end,axis_tool=[0,1,0]))["passes"]
    assert not run(translation=[[0,0,0],[.003,.004,.001]])["passes"]
    for invalid in (dict(start,axis_tool=[0,0,0]),dict(start,max_angle_rad=-1),dict(start,min_straight_lead_m=-.1),
                    dict(axis_tool=[1,0,0],max_angle_rad=0,min_straight_lead_m=0,connector_point_m=[0,0,0])):
        with pytest.raises(ValueError): run(s=invalid)


def test_endpoint_without_straight_after_full_trim_and_sharp_reversal():
    from projects.manipulator.drive_mount_gravity import _cable_routes,_cable_clearance
    def record(points,radii):
        routes=_cable_routes([dict(name="s",points_m=points,bend_radii_m=radii,linear_density_kg_m=.1)])
        limit=dict(axis_tool=[1,0,0],max_angle_rad=.01,min_straight_lead_m=.001)
        return _cable_clearance(routes,dict(routes={"s":dict(endpoints={"start":limit})},obstacles=[]))["endpoints"][0]
    full=record([[0,0,0],[.01,0,0],[.01,.03,0]],[.01])
    assert full["angle_passes"] and not full["passes"] and full["straight_lead_m"]==0
    reverse=record([[0,0,0],[.01,0,0],[.005,0,0]],[0])
    assert reverse["passes"] and reverse["straight_lead_m"]==.01


def test_tool_point_force_matches_virtual_work_at_two_poses_and_updates_static_capacity():
    import numpy as np
    from core.assembly import forward_kinematics,transform_point
    from projects.manipulator.drive_mount_gravity import _arm_and_parts
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    arm,_,_=_arm_and_parts(rows,None)
    poses={"home":[0]*6,"bent":[.25,.4,-.5,.6,.3,.25]}
    base=dict(tool_mass_kg=.1,tool_com_m=[.01,0,0],payload_kg=2.,payload_com_m=[.04,.03,-.02])
    item=dict(name="pull",point_m=[.08,.03,.02],force_n=[1,-2,3])
    def run(items,payload=2.):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(base,payload_kg=payload,external_point_forces=items),
                                   size_static_payload=True)["static_holding"]
    out=run([item]); bare=run([])
    for label,q in poses.items():
        tool=forward_kinematics(arm,q).tool
        force=tool[:3,:3]@item["force_n"]
        assert out["poses"][label]["external_forces_world"]["pull"]["force_n"]==pytest.approx(force)
        for i,axis in enumerate(names):
            plus,minus=np.array(q,dtype=float),np.array(q,dtype=float)
            plus[i]+=1e-6; minus[i]-=1e-6
            p=transform_point(forward_kinematics(arm,plus).tool,item["point_m"])
            m=transform_point(forward_kinematics(arm,minus).tool,item["point_m"])
            # Applied world force is held constant in this virtual displacement.
            expected=-np.dot(force,p-m)/2e-6
            row=out["poses"][label]["joints"][axis]
            assert row["components_nm"]["external_forces_nm"]==pytest.approx(expected,abs=1e-8)
            assert row["signed_holding_nm"]-bare["poses"][label]["joints"][axis]["signed_holding_nm"]==pytest.approx(expected,abs=1e-8)
    maximum=out["payload_capacity"]["peak"]["maximum_payload_kg"]
    assert maximum!=pytest.approx(bare["payload_capacity"]["peak"]["maximum_payload_kg"])
    assert run([item],maximum-.00001)["all_peak_checks_pass"]
    assert not run([item],maximum+.00001)["all_peak_checks_pass"]
    balanced=run([item,dict(item,name="reverse",force_n=[-1,2,-3])])
    assert balanced["payload_capacity"]["peak"]["maximum_payload_kg"]==bare["payload_capacity"]["peak"]["maximum_payload_kg"]


def test_external_point_force_input_validation_and_zero():
    from projects.manipulator.drive_mount_gravity import _external_forces
    item=dict(name="pull",point_m=[.01,0,0],force_n=[0,0,0])
    assert _external_forces([item])==[item] and _external_forces([])==[]
    for invalid in (None,[item,item],[dict(item,point_m=[0,0])],[dict(item,force_n=[True,0,0])],
                    [dict(item,force_n=[0,0,float("nan")])],[dict(item,name=" ")],[dict(item,frame="world")]):
        with pytest.raises(ValueError):
            _external_forces(invalid)


def test_world_force_at_tool_point_matches_gravity_mass_and_capacity_at_all_poses():
    from core.assembly import gravity_vector
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    base=dict(tool_mass_kg=.12,tool_com_m=[.01,0,0],payload_kg=1.,payload_com_m=[.05,.01,-.03])
    point=[.08,.03,.02]
    force=(gravity_vector()*.4).tolist()
    item=dict(name="weight",point_m=point,force_n=force)
    poses={"home":[0]*6,"tilted":[.4,-.6,.3,.7,.9,-.5]}
    def run(**patch):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(base,**patch),size_static_payload=True,
                                   size_payload_com_direction=[1,2,0])["static_holding"]
    world=run(external_point_forces=[dict(item,force_frame="world")])
    weight=run(fixture_mass_kg=.4,fixture_com_m=point)
    tool=run(external_point_forces=[dict(item,force_frame="tool")])
    implicit=run(external_point_forces=[item])
    for pose in poses:
        applied=world["poses"][pose]["external_forces_world"]["weight"]
        assert applied["force_n"]==force
        assert applied["point_m"]==tool["poses"][pose]["external_forces_world"]["weight"]["point_m"]
        for axis in names:
            torque=world["poses"][pose]["external_force_holding_nm"]["weight"][axis]
            assert torque==pytest.approx(weight["poses"][pose]["joints"][axis]["components_nm"]["fixture_nm"])
        assert implicit["poses"][pose]==tool["poses"][pose]
    assert tool["poses"]["tilted"]["external_forces_world"]["weight"]["force_n"]!=pytest.approx(force)
    for mode in ("peak","continuous_proxy"):
        for kind,field in [("payload_capacity","maximum_payload_kg"),("payload_com_direction_capacity","maximum_distance_m")]:
            assert world[kind][mode][field]==pytest.approx(weight[kind][mode][field])
    for invalid in (None,False,"base","WORLD"):
        with pytest.raises(ValueError,match="force_frame"):
            run(external_point_forces=[dict(item,force_frame=invalid)])


def test_pose_dependent_tether_replays_world_force_and_slack_capacity():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    base=dict(tool_mass_kg=.1,tool_com_m=[0]*3,payload_kg=2.,payload_com_m=[.04,0,0])
    item=dict(name="pull",point_m=[.02,0,0],anchor_world_m=[.7,-.1,.03],stiffness_n_m=50,rest_length_m=.1)
    def run(**patch):
        return drive_mount_gravity(rows,masses,{"home":[0]*6},static_loads=dict(base,**patch),size_static_payload=True)["static_holding"]
    out=run(spring_tethers=[item])
    tether=out["poses"]["home"]["spring_tethers"]["pull"]
    distance=math.dist(tether["point_world_m"],item["anchor_world_m"])
    assert tether["tension_n"]==pytest.approx(50*(distance-.1))
    force=[50*(distance-.1)*(b-a)/distance for a,b in zip(tether["point_world_m"],item["anchor_world_m"])]
    replay=run(external_point_forces=[dict(name="force",point_m=item["point_m"],force_frame="world",force_n=force)])
    assert out["payload_capacity"]["peak"]["maximum_payload_kg"]==pytest.approx(replay["payload_capacity"]["peak"]["maximum_payload_kg"])
    for axis in names:
        assert tether["holding_nm"][axis]==pytest.approx(replay["poses"]["home"]["external_force_holding_nm"]["force"][axis])
    slack=run(spring_tethers=[dict(item,anchor_world_m=tether["point_world_m"])])
    dead=slack["poses"]["home"]["spring_tethers"]["pull"]
    assert dead["direction_world"] is None and dead["slack_m"]==.1 and dead["tension_n"]==0
    assert slack["payload_capacity"]["peak"]==run()["payload_capacity"]["peak"]
    for patch in (dict(rest_length_m=-1),dict(stiffness_n_m=0),dict(anchor_world_m=[0,0])):
        with pytest.raises(ValueError):
            run(spring_tethers=[dict(item,**patch)])


def test_tether_design_limits_ties_unrated_and_independent_capacity():
    rows,masses,_=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    poses={"first":[0]*6,"repeat":[0]*6}
    base=dict(tool_mass_kg=0.,tool_com_m=[0]*3,payload_kg=0.,payload_com_m=[0]*3)
    item=dict(name="return",point_m=[0,0,0],anchor_world_m=[.7,.2,-.1],rest_length_m=.01,stiffness_n_m=5.)
    slack=dict(item,name="loose",rest_length_m=1.)
    def run(**limits):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(base,spring_tethers=[dict(item,**limits),slack]),
                                   size_static_payload=True)["static_holding"]
    plain=run()
    assert plain["spring_tether_limits"]["all_limits_pass"] is None
    demand=plain["poses"]["first"]["spring_tethers"]["return"]
    hit=run(max_tension_n=demand["tension_n"],max_extension_m=demand["extension_m"])
    check=hit["spring_tether_limits"]
    assert check["all_limits_pass"] and check["unrated_tethers"]==["loose"]
    for row in check["tethers"]["return"]["criteria"].values():
        assert row["governing_poses"]==["first","repeat"] and row["margin"]==0
    blocked=run(max_tension_n=0,max_extension_m=1.)
    assert not blocked["spring_tether_limits"]["all_limits_pass"]
    assert blocked["poses"]["first"]["spring_tethers"]["return"]["limits"]["extension_m"]["passes"]
    assert blocked["payload_capacity"]==plain["payload_capacity"]
    for bad in (dict(max_extension_m=-1),dict(max_tension_n=float("nan")),dict(max_tension_n=False)):
        with pytest.raises(ValueError): run(**bad)


def test_sampled_tether_path_catches_interior_peak_and_leaves_payload_study_unchanged():
    rows,masses,_=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    poses={"left":[-1.,0,0,0,0,0],"right":[1.,0,0,0,0,0]}
    tether=dict(name="spring",point_m=[0,0,0],anchor_world_m=[-1.,.15,0],rest_length_m=1.,stiffness_n_m=10.,
                max_tension_n=5.,max_extension_m=.5)
    base=dict(tool_mass_kg=0.,tool_com_m=[0]*3,payload_kg=0.,payload_com_m=[.01,0,0],spring_tethers=[tether])
    def run(n,waypoints):
        return drive_mount_gravity(rows,masses,poses,size_static_payload=True,
                static_loads=dict(base,spring_tether_path=dict(waypoints=waypoints,intervals_per_segment=n)))["static_holding"]
    ends=run(1,["left","right"])
    assert ends["spring_tether_path"]["all_limits_pass"] and ends["spring_tether_limits"]["all_limits_pass"]
    result=run(4,["left","right","left"])
    path=result["spring_tether_path"]
    assert result["payload_capacity"]==ends["payload_capacity"] and result["spring_tether_limits"]["all_limits_pass"]
    assert path["samples_evaluated"]==9 and not path["all_limits_pass"]
    row=path["tethers"]["spring"]
    assert row["fraction"]==.5 and row["joint_angles_rad"]==[0]*6 and row["segment_index"]==0
    assert row["tension_n"]==pytest.approx(10*(math.dist(row["point_world_m"],tether["anchor_world_m"])-1))
    assert row["limits"]["extension_m"]["margin"]<0
    for n,names in [(0,["left","right"]),(2,["left","missing"]),(1001,["left","right"]),(True,["left","right"])]:
        with pytest.raises(ValueError):
            run(n,names)


def test_path_peak_tether_torque_matches_signed_same_sample_static_replays():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    qs=[[0,i*.15,-i*.1,0,0,0] for i in range(5)]
    poses={str(i):q for i,q in enumerate(qs)}
    base=dict(point_m=[.03,0,0],rest_length_m=0,stiffness_n_m=10.)
    tethers=[dict(base,name="upper",anchor_world_m=[.63,.65,0]),dict(base,name="lower",anchor_world_m=[.63,-.35,0])]
    load=dict(tool_mass_kg=0.,tool_com_m=[0]*3,payload_kg=0.,payload_com_m=[0]*3,spring_tethers=tethers,
              spring_tether_path=dict(waypoints=["0","4"],intervals_per_segment=4))
    out=drive_mount_gravity(rows,masses,poses,static_loads=load)["static_holding"]
    shoulder=out["poses"]["0"]["spring_tethers"]
    assert shoulder["upper"]["holding_nm"][names[1]]*shoulder["lower"]["holding_nm"][names[1]]<0
    for joint in names:
        rows_at_sites=[out["poses"][str(i)]["joints"][joint]["components_nm"]["tethers_nm"] for i in range(5)]
        peak=out["spring_tether_path"]["peak_holding_by_joint"][joint]
        site=round(4*peak["fraction"])
        assert peak["absolute_holding_nm"]==pytest.approx(max(map(abs,rows_at_sites)),abs=1e-12)
        assert peak["signed_holding_nm"]==pytest.approx(rows_at_sites[site],abs=1e-12)
        assert math.fsum(peak["contributions_nm"].values())==peak["signed_holding_nm"]
    independent=sum(max(abs(out["poses"][str(i)]["spring_tethers"][t["name"]]["holding_nm"][names[1]]) for i in range(5)) for t in tethers)
    assert independent>out["spring_tether_path"]["peak_holding_by_joint"][names[1]]["absolute_holding_nm"]


def test_full_holding_path_replays_all_component_loads_and_missing_proxy():
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    rows[0].pop("motor_continuous_torque_nm")
    masses["axes"][names[3]]["mass_kg"]=1.
    poses={"a":[0,-.6,0,0,0,0],"mid":[0]*6,"b":[0,.6,0,0,0,0]}
    load=dict(tool_mass_kg=.3,tool_com_m=[.1,0,0],payload_kg=2.,payload_com_m=[.08,0,0],
              fixture_mass_kg=.5,fixture_com_m=[.01,.01,0],bolt_hardware=[dict(name="b",mass_kg=.1,com_m=[.1,0,0])],
              cable_routes=[dict(name="wire",linear_density_kg_m=.1,points_m=[[0,0,0],[.1,0,0]])],
              external_point_forces=[dict(name="f",point_m=[.08,0,0],force_n=[0,-1,0],force_frame="world")],
              spring_tethers=[dict(name="slack",point_m=[0,0,0],anchor_world_m=[0,0,0],rest_length_m=1.,stiffness_n_m=5)])
    def run(**extra):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(load,**extra),size_static_payload=True)["static_holding"]
    reference=run()
    path=run(static_holding_path=dict(waypoints=["a","b","a"],intervals_per_segment=2))
    assert path["payload_capacity"]==reference["payload_capacity"]
    result=path["static_holding_path"]
    assert result["samples_evaluated"]==5 and result["all_continuous_proxy_checks_pass"] is None
    assert result["by_joint"][names[0]]["continuous_proxy"] is None
    assert result["by_joint"][names[1]]["peak"]["fraction"]==.5
    for axis,record in result["by_joint"].items():
        rows_at_poses=[p["joints"][axis] for p in reference["poses"].values()]
        for mode,slack in [("peak","output_headroom_nm"),("continuous_proxy","continuous_output_headroom_nm")]:
            if record[mode] is None: continue
            best=min(rows_at_poses,key=lambda r:r[slack])
            assert record[mode]["headroom_nm"]==best[slack]
            assert record[mode]["components_nm"]==best["components_nm"]
            assert record[mode]["utilization"]==pytest.approx(abs(best["signed_holding_nm"])/record[mode]["limit_nm"])
    with pytest.raises(ValueError):
        run(static_holding_path=dict(waypoints=["a","missing"],intervals_per_segment=2))


def test_path_payload_center_box_matches_eight_explicit_corners_and_keeps_nominal():
    from itertools import product
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    poses={"left":[0,-.4,.3,.2,-.1,0],"right":[.3,.4,-.3,-.2,.1,.2]}
    path=dict(waypoints=["left","right"],intervals_per_segment=2)
    center=[.05,.03,-.02]; widths=[.01,.008,.006]
    def run(c,p):
        loads=dict(tool_mass_kg=.2,tool_com_m=[.03,0,.02],payload_kg=4.,payload_com_m=c,static_holding_path=p)
        return drive_mount_gravity(rows,masses,poses,static_loads=loads)["static_holding"]["static_holding_path"]
    original=run(center,path)
    robust=run(center,dict(path,payload_com_tolerance_m=widths))
    assert robust["by_joint"]==original["by_joint"]
    corners=[list(v) for v in product(*[(c-w,c+w) for c,w in zip(center,widths)])]
    explicit=[run(c,path) for c in corners]
    for axis in names:
        for mode in ("peak","continuous_proxy"):
            witness=robust["placement_tolerance"]["by_joint"][axis][mode]
            worst=min(v["by_joint"][axis][mode]["headroom_nm"] for v in explicit)
            assert witness["headroom_nm"]==pytest.approx(worst,abs=1e-12)
            replay=explicit[corners.index(witness["payload_com_m"])]["by_joint"][axis][mode]
            assert witness["signed_holding_nm"]==pytest.approx(replay["signed_holding_nm"],abs=1e-12)
    for invalid in (None,[-1,0,0],[0,0],[0,0,float("nan")]):
        with pytest.raises(ValueError):
            run(center,dict(path,payload_com_tolerance_m=invalid))


def test_path_payload_interval_intersects_explicit_pose_center_corners_and_replays():
    from itertools import product
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    all_poses={"a":[0,-.4,0,0,0,0],"mid":[0]*6,"b":[0,.4,0,0,0,0]}
    center=[.05,.03,.01]; widths=[.002,.001,.003]
    def run(poses,c,**extra):
        load=dict(tool_mass_kg=.5,tool_com_m=[.01,0,0],payload_kg=1.,payload_com_m=c,**extra)
        return drive_mount_gravity(rows,masses,poses,static_loads=load,size_static_payload=True)["static_holding"]
    path=dict(waypoints=["a","b"],intervals_per_segment=2,size_payload=True)
    active={k:all_poses[k] for k in ("a","b")}
    capacity=run(active,center,static_holding_path=dict(path,payload_com_tolerance_m=widths))["static_holding_path"]["payload_capacity"]
    corners=[run(all_poses,list(c))["payload_capacity"] for c in product(*[(x-t,x+t) for x,t in zip(center,widths)])]
    for mode in ("peak","continuous_proxy"):
        entry=capacity[mode]
        assert entry["maximum_payload_kg"]==pytest.approx(min(c[mode]["maximum_payload_kg"] for c in corners))
        witness=entry["upper_witnesses"][0]
        assert witness["joint"]==names[1] and witness["fraction"]==.5
        replay=run({"w":witness["joint_angles_rad"]},witness["payload_com_m"])["payload_capacity"][mode]
        assert entry["maximum_payload_kg"]==pytest.approx(replay["maximum_payload_kg"])
    rows[0].pop("motor_continuous_torque_nm")
    proxy=run(active,center,static_holding_path=path)["static_holding_path"]["payload_capacity"]["continuous_proxy"]
    assert proxy["status"]=="unassessed" and proxy["missing_ratings"][0]["joint"]==names[0]
    with pytest.raises(ValueError): run(active,center,static_holding_path=dict(path,size_payload=1))


def test_workpiece_linear_acceleration_equivalent_world_force_and_path_mass_scaling():
    from core.assembly import gravity_vector
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    poses={"a":[0,-.3,.4,.2,0,0],"b":[.4,.3,-.4,-.3,.2,.4]}
    c=[.05,.03,-.02]; mass=2.
    base=dict(tool_mass_kg=.3,tool_com_m=[.02,0,0],payload_kg=mass,payload_com_m=c,
              static_holding_path=dict(waypoints=["a","b"],intervals_per_segment=2,size_payload=True,payload_com_tolerance_m=[.003]*3))
    def run(**patch):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(base,**patch),size_static_payload=True)["static_holding"]
    acceleration=[1.5,-.3,2.]
    loaded=run(payload_linear_acceleration_world_m_s2=acceleration)
    replay=run(external_point_forces=[dict(name="inertial",force_frame="world",point_m=c,force_n=[-mass*v for v in acceleration])])
    for label in poses:
        for axis in names:
            row=loaded["poses"][label]["joints"][axis]
            equivalent=replay["poses"][label]["joints"][axis]
            assert row["signed_holding_nm"]==pytest.approx(equivalent["signed_holding_nm"],abs=1e-12)
            assert row["workpiece_breakdown_nm"]["linear_acceleration"]==pytest.approx(equivalent["components_nm"]["external_forces_nm"],abs=1e-12)
            assert sum(row["workpiece_breakdown_nm"].values())==pytest.approx(row["components_nm"]["workpiece_nm"],abs=1e-12)
    baseline=run()
    doubled=run(payload_linear_acceleration_world_m_s2=(-gravity_vector()).tolist())
    zero=run(payload_linear_acceleration_world_m_s2=[0,0,0])
    for mode in ("peak","continuous_proxy"):
        capacity=baseline["static_holding_path"]["payload_capacity"][mode]["maximum_payload_kg"]
        assert doubled["static_holding_path"]["payload_capacity"][mode]["maximum_payload_kg"]==pytest.approx(capacity/2)
        assert zero["static_holding_path"]["payload_capacity"][mode]["maximum_payload_kg"]==capacity
    freefall=run(payload_linear_acceleration_world_m_s2=gravity_vector().tolist())
    assert freefall["static_holding_path"]["payload_capacity"]["peak"]["maximum_payload_kg"] is None
    assert freefall["static_holding_path"]["payload_capacity"]["peak"]["status"]=="feasible"
    for bad in (None,[1,2],[0,float("nan"),0],[False,0,0]):
        with pytest.raises(ValueError,match="Payload acceleration"):
            run(payload_linear_acceleration_world_m_s2=bad)


def test_quintic_workpiece_acceleration_independent_fk_differences_and_capacity_replay():
    import numpy as np
    from core.assembly import forward_kinematics,transform_point
    from projects.manipulator.drive_mount_gravity import _arm_and_parts,_payload_point_acceleration
    rows,masses,names=study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=40.,
                   output_torque_rating_nm=150.,motor_continuous_torque_nm=20.)
    arm,_,_=_arm_and_parts(rows,None)
    a=np.array([.1,-.4,.3,.7,-.3,.2]); b=np.array([-.6,.7,.1,-.4,.2,-.7])
    center=[.08,.03,.02]; duration=1.7
    def position(t):
        u=t/duration
        q=a+(b-a)*(10*u**3-15*u**4+6*u**5)
        return transform_point(forward_kinematics(arm,q).tool,center)
    for u in (.25,.5,.75):
        t=u*duration; h=.0001
        q=a+(b-a)*(10*u**3-15*u**4+6*u**5)
        v=(b-a)*30*u*u*(1-u)**2/duration
        acc=(b-a)*60*u*(1-u)*(1-2*u)/duration**2
        measured=(position(t+h)-2*position(t)+position(t-h))/h**2
        calc=_payload_point_acceleration(forward_kinematics(arm,q),names,position(t),v,acc)
        assert calc==pytest.approx(measured,abs=2e-7)
    base=dict(tool_mass_kg=.4,tool_com_m=[.02,0,0],payload_kg=2.,payload_com_m=center)
    path=dict(waypoints=["a","b"],intervals_per_segment=4,segment_durations_s=[duration],size_payload=True)
    def run(p,**extra):
        return drive_mount_gravity(rows,masses,{"a":a.tolist(),"b":b.tolist()},static_loads=dict(base,static_holding_path=p,**extra))["static_holding"]["static_holding_path"]
    result=run(path)
    witness=result["payload_capacity"]["peak"]["upper_witnesses"][0]
    replay=drive_mount_gravity(rows,masses,{"site":witness["joint_angles_rad"]},static_loads=dict(base,
        payload_linear_acceleration_world_m_s2=witness["payload_acceleration_world_m_s2"]),size_static_payload=True)
    assert result["payload_capacity"]["peak"]["maximum_payload_kg"]==pytest.approx(replay["static_holding"]["payload_capacity"]["peak"]["maximum_payload_kg"])
    endpoints=run(dict(path,intervals_per_segment=1))
    assert all(v["peak"]["payload_acceleration_world_m_s2"]==[0]*3 for v in endpoints["by_joint"].values())
    for bad in ([],None,[0],[-.1]):
        with pytest.raises(ValueError): run(dict(path,segment_durations_s=bad))
    with pytest.raises(ValueError): run(dict(path,payload_com_tolerance_m=[.001,0,0]))
    with pytest.raises(ValueError): run(path,payload_linear_acceleration_world_m_s2=[0,0,0])


def test_exact_quintic_output_motor_speed_bounds_ties_reverse_missing_and_zero():
    from projects.manipulator.drive_mount_gravity import _quintic_speed_ratings
    names=["a","b"]
    rows=[dict(axis="b",ratio=2,motor_max_speed_rad_s=10,output_speed_rating_rad_s=5),
          dict(axis="a",ratio=4,motor_max_speed_rad_s=8,output_speed_rating_rad_s=2)]
    poses={"from":[0,0],"to":[-1,0]}
    def run(t):
        return _quintic_speed_ratings(rows,names,poses,["from","to","from"],[t,2*t])
    result=run(.9375)
    s=result["segments"][0]
    assert result["passes"] and s["minimum_duration_s"]==.9375 and s["peak_time_s"]==.46875
    assert s["by_joint"]["a"]["motor"]["signed_peak_rad_s"]==-8 and s["by_joint"]["a"]["output"]["signed_peak_rad_s"]==-2
    assert {r["side"] for r in s["governing_limits"]}=={"motor","output"}
    assert result["segments"][1]["by_joint"]["a"]["motor"]["signed_peak_rad_s"]==4
    assert not run(.937499999)["passes"]
    rows[0].pop("motor_max_speed_rad_s")
    partial=run(1)
    assert partial["passes"] is None and partial["output_passes"] and partial["segments"][0]["minimum_duration_s"] is None
    rows[1]["output_speed_rating_rad_s"]=0
    blocked=run(1)["segments"][0]
    assert not blocked["passes"] and blocked["minimum_duration_status"]=="infeasible"
    rows[1]["output_speed_rating_rad_s"]=-1
    with pytest.raises(ValueError): run(1)


def test_path_rotor_shaft_demand_excludes_rotor_from_gearbox_and_preserves_capacity():
    rows,masses,names = study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.5,motor_torque_rating_nm=.1,output_torque_rating_nm=10.)
    path = dict(waypoints=["a","b"],intervals_per_segment=4,segment_durations_s=[1.])
    loads = dict(tool_mass_kg=0.,tool_com_m=[0]*3,payload_kg=0.,payload_com_m=[0]*3)
    def run(p):
        return drive_mount_gravity(rows,masses,{"a":[0]*6,"b":[1,0,0,0,0,0]},
                static_loads=dict(loads,static_holding_path=p))["static_holding"]["static_holding_path"]
    def assess(value):
        return run(dict(path,motor_rotor_inertia_kg_m2=value))["rotor_torque"]
    j = names[0]
    r = assess({j:.01})
    motor = r["by_joint"][j]["motor_peak"]
    assert not r["motor_peak_passes"] and r["gearbox_output_passes"]
    assert motor["time_s"]==.25 and motor["joint_acceleration_rad_s2"]==5.625
    assert motor["signed_demand_nm"]==pytest.approx(.5625)
    assert motor["output_equivalent_rotor_torque_nm"]==pytest.approx(5.625)
    assert r["by_joint"][j]["gearbox_output"]["signed_demand_nm"]==0.
    assert assess({j:0.})["motor_peak_passes"]
    assert "rotor_torque" not in run(path)
    for value in ({j:-.1},{"absent":1.},{},None,{j:True}):
        with pytest.raises(ValueError): assess(value)
    with pytest.raises(ValueError):
        run(dict(waypoints=["a","b"],intervals_per_segment=4,motor_rotor_inertia_kg_m2={j:0.}))


def test_timed_curve_transfer_uses_output_power_and_curve_uses_net_motor_power():
    from projects.manipulator.drive_mount_gravity import _timed_curve_point
    curve = [(0,2.),(10,1.)]
    settings = (curve,[(0,.5),(10,.3)],(.8,.6,.5))
    # A backdriven output decelerating in the negative direction can drive the motor.
    r = _timed_curve_point(settings,10.,-2.,-1.,5.,.2)
    assert r["transfer_mode"]=="backdriving" and r["motor_power_mode"]=="driving"
    assert r["load_at_motor_nm"]==pytest.approx(1.2) and r["motor_nm"]==pytest.approx(-.8)
    assert r["passes"] and r["available_nm"]==1.5
    r = _timed_curve_point(settings,10.,0.,-1.,5.,.2)
    assert r["rating_curve"]=="braking" and not r["passes"] and r["available_nm"]==pytest.approx(.4)
    r = _timed_curve_point(settings,10.,0.,0.,5.,.2)
    assert r["rating_curve"]=="primary" and r["motor_nm"]==4. and r["transfer_mode"]=="holding"
    assert _timed_curve_point((curve,None,(1,1,1)),10.,0.,-1.,5.,0.)["passes"] is None
    assert _timed_curve_point(([(2,1),(10,1)],None,(1,1,1)),10.,0.,0.,5.,0.)["status"]=="outside_speed_range"
    assert _timed_curve_point(settings,10.,0.,3.,5.,0.)["status"]=="outside_speed_range"


def test_timed_curve_preserves_worst_covered_and_independent_peak():
    rows,masses,names = study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.9,running_transfer_efficiency=.9,
                   motor_torque_rating_nm=100.,output_torque_rating_nm=1000.)
    axis = names[0]
    p = dict(waypoints=["a","b"],intervals_per_segment=4,segment_durations_s=[1],
             motor_rotor_inertia_kg_m2={axis:.01},motor_running_envelopes={axis:dict(motor_running_curve=[[0,2],[20,2]])})
    load = dict(tool_mass_kg=0.,tool_com_m=[0]*3,payload_kg=0.,payload_com_m=[0]*3,static_holding_path=p)
    def run():
        return drive_mount_gravity(rows,masses,{"a":[0]*6,"b":[1,0,0,0,0,0]},static_loads=load)["static_holding"]["static_holding_path"]["rotor_torque"]["running_envelopes"]
    result = run()
    assert result["curve_passes"] is None and result["motor_peak_passes"]
    axis_result = result["by_joint"][axis]
    assert axis_result["peak_braking_demand"]["time_s"]==.75
    assert axis_result["peak_braking_demand"]["motor_nm"]==pytest.approx(-.5625)
    assert axis_result["curve"]["status"]=="missing_curve" and axis_result["curve"]["time_s"]==.75
    assert axis_result["worst_covered"]["time_s"]==.25 and not axis_result["all_samples_covered"]
    p["motor_running_envelopes"][axis]["motor_braking_curve"]=[[0,2],[20,2]]
    assert run()["curve_passes"]
    p["motor_running_envelopes"][axis]["running_transfer_efficiency"]=0.
    with pytest.raises(ValueError): run()


def test_timed_rotor_rms_weights_squared_shaft_torque_by_each_segment_duration():
    rows,masses,names = study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.8,running_transfer_efficiency=.75,
                   motor_torque_rating_nm=10.,output_torque_rating_nm=1000.)
    axis = names[0]
    p = dict(waypoints=["a","b","a"],intervals_per_segment=4,segment_durations_s=[1.,2.],
             motor_rotor_inertia_kg_m2={axis:.01},motor_running_envelopes={axis:{}})
    load = dict(tool_mass_kg=0.,tool_com_m=[0]*3,payload_kg=0.,payload_com_m=[0]*3,static_holding_path=p)
    def run():
        return drive_mount_gravity(rows,masses,{"a":[0]*6,"b":[1,0,0,0,0,0]},static_loads=load)["static_holding"]["static_holding_path"]["rotor_torque"]["running_envelopes"]
    # For base yaw and no applied payload the sampled motor torque is pure rotor inertia.
    # At fractions 1/4 and 3/4 its magnitude is 0.5625 / T² and at all other sites it is zero.
    expected_integral = 2*(.5625**2/4 + (.5625/4)**2/2)
    result = run()
    r = result["by_joint"][axis]["rms"]
    assert r["duration_s"]==3. and r["integrated_squared_torque_nm2_s"]==pytest.approx(expected_integral)
    assert r["rms_motor_torque_nm"]==pytest.approx(math.sqrt(expected_integral/3))
    assert result["continuous_rms_passes"] is None and r["headroom_nm"] is None
    rows[0]["motor_continuous_torque_nm"] = .24
    assert not run()["continuous_rms_passes"]
    rows[0]["motor_continuous_torque_nm"] = .25
    result = run()
    assert result["continuous_rms_passes"] and result["curve_passes"] is None


def test_loaded_dwell_by_waypoint_occurrence_and_elapsed_witnesses():
    rows,masses,names = study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.8,running_transfer_efficiency=.9,
                   motor_torque_rating_nm=100.,output_torque_rating_nm=1000.,motor_continuous_torque_nm=10.)
    axis = names[1]
    path = dict(waypoints=["a","b","a"],intervals_per_segment=4,segment_durations_s=[1.,2.],
                motor_rotor_inertia_kg_m2={axis:.001},motor_running_envelopes={axis:{}})
    loads = dict(tool_mass_kg=.2,tool_com_m=[.02,0,0],payload_kg=10.,payload_com_m=[.08,.01,0])
    poses = {"a":[0]*6,"b":[0,.8,-.7,0,.2,0]}
    def run(p):
        return drive_mount_gravity(rows,masses,poses,static_loads=dict(loads,static_holding_path=p))["static_holding"]
    def axis_rms(report):
        return report["static_holding_path"]["rotor_torque"]["running_envelopes"]["by_joint"][axis]["rms"]
    ref = run(path)
    out = run(dict(path,waypoint_dwell_s=[.5,1.,2.]))
    r = axis_rms(out)
    shaft = [ref["poses"][k]["joints"][axis]["signed_motor_holding_nm"] for k in path["waypoints"]]
    expected = sum(t*q*q for t,q in zip([.5,1.,2.],shaft))
    assert [x["signed_motor_torque_nm"] for x in r["dwells"]]==pytest.approx(shaft)
    assert [x["arrival_s"] for x in r["dwells"]]==[0,1.5,4.5]
    assert [x["departure_s"] for x in r["dwells"]]==[.5,2.5,6.5]
    assert [x["waypoint_index"] for x in r["dwells"]]==[0,1,2]
    assert r["dwell_squared_torque_nm2_s"]==pytest.approx(expected)
    assert r["motion_squared_torque_nm2_s"]==axis_rms(ref)["integrated_squared_torque_nm2_s"]
    assert r["rms_motor_torque_nm"]==pytest.approx(math.sqrt((expected+r["motion_squared_torque_nm2_s"])/6.5))
    assert [s["peak_time_s"] for s in out["static_holding_path"]["speed_ratings"]["segments"]]==[1,3.5]
    for invalid in ([1.],None,[0,False,1],[0,-1,0],[0,math.inf,0]):
        with pytest.raises(ValueError): run(dict(path,waypoint_dwell_s=invalid))
    with pytest.raises(ValueError):
        run(dict(waypoints=["a","b"],intervals_per_segment=2,waypoint_dwell_s=[0,1]))


def test_release_schedule_equals_loaded_and_empty_legs_with_separate_holds():
    rows,masses,names = study_inputs()
    for row in rows:
        row.update(ratio=10.,blocked_output_transfer_factor=.8,running_transfer_efficiency=.9,
                   motor_torque_rating_nm=100.,output_torque_rating_nm=1000.,motor_continuous_torque_nm=10.)
    axis = names[1]
    base = dict(intervals_per_segment=4,motor_rotor_inertia_kg_m2={axis:.005},motor_running_envelopes={axis:{}})
    poses = {"a":[0]*6,"b":[0,.8,-.7,0,.2,0]}
    def run(payload,**path):
        load = dict(tool_mass_kg=.4,tool_com_m=[.05,0,0],payload_kg=payload,payload_com_m=[.1,0,0],
                    static_holding_path=dict(base,**path))
        return drive_mount_gravity(rows,masses,poses,static_loads=load)["static_holding"]["static_holding_path"]
    def motor(report):
        return report["rotor_torque"]["running_envelopes"]["by_joint"][axis]
    outbound = motor(run(20.,waypoints=["a","b"],segment_durations_s=[1.5],waypoint_dwell_s=[.5,.4]))
    back = motor(run(0.,waypoints=["b","a"],segment_durations_s=[2.],waypoint_dwell_s=[.9,.3]))
    switch = dict(waypoint_index=1,pre_release_dwell_s=.4,post_release_dwell_s=.9)
    path = dict(waypoints=["a","b","a"],segment_durations_s=[1.5,2.],waypoint_dwell_s=[.5,0,.3],payload_release=switch)
    out = run(20.,**path)
    m = motor(out)
    for k in ("motion_squared_torque_nm2_s","dwell_squared_torque_nm2_s","integrated_squared_torque_nm2_s"):
        assert m["rms"][k]==pytest.approx(outbound["rms"][k]+back["rms"][k])
    assert m["motor_peak"]["headroom_nm"]==min(outbound["motor_peak"]["headroom_nm"],back["motor_peak"]["headroom_nm"])
    assert [v["signed_motor_torque_nm"] for v in m["rms"]["dwells"]]==pytest.approx(
            [v["signed_motor_torque_nm"] for r in (outbound,back) for v in r["rms"]["dwells"]])
    assert [v["payload_kg"] for v in m["rms"]["dwells"]]==[20.,20.,0.,0.]
    assert out["payload_release"]["time_s"]==2.4 and out["samples_evaluated"]==10
    assert [v["peak_time_s"] for v in out["speed_ratings"]["segments"]]==[1.25,4.3]
    for change in (dict(size_payload=True),dict(waypoint_dwell_s=[0,1,0]),
                   dict(payload_release=dict(switch,waypoint_index=2)),dict(payload_release=dict(switch,post_release_dwell_s=-1))):
        with pytest.raises(ValueError): run(20.,**dict(path,**change))


def test_pickup_transfer_release_matches_three_independent_mass_cases():
    rows,masses,names = study_inputs()
    axis = names[2]
    for row in rows:
        row.update(ratio=20.,blocked_output_transfer_factor=.85,running_transfer_efficiency=.9,
                   motor_torque_rating_nm=100.,output_torque_rating_nm=1000.,motor_continuous_torque_nm=10.)
    base = dict(intervals_per_segment=4,motor_rotor_inertia_kg_m2={axis:.005},motor_running_envelopes={axis:{}})
    poses = {"a":[0]*6,"b":[0,.8,-.7,0,.2,0],"c":[0,-.4,.6,0,-.2,0]}
    def run(payload,**p):
        load = dict(tool_mass_kg=.4,tool_com_m=[.05,0,0],payload_kg=payload,payload_com_m=[.1,0,0],
                    static_holding_path=dict(base,**p))
        return drive_mount_gravity(rows,masses,poses,static_loads=load)["static_holding"]["static_holding_path"]
    def motor(out):
        return out["rotor_torque"]["running_envelopes"]["by_joint"][axis]
    legs = [motor(run(kg,waypoints=pts,segment_durations_s=[duration],waypoint_dwell_s=dwell))
            for kg,pts,duration,dwell in [(0.,["a","b"],1.,[.1,.2]),(20.,["b","c"],2.,[.3,.4]),(0.,["c","a"],1.5,[.5,.6])]]
    pickup = dict(waypoint_index=1,pre_pickup_dwell_s=.2,post_pickup_dwell_s=.3)
    release = dict(waypoint_index=2,pre_release_dwell_s=.4,post_release_dwell_s=.5)
    path = dict(waypoints=["a","b","c","a"],segment_durations_s=[1.,2.,1.5],waypoint_dwell_s=[.1,0,0,.6],
                payload_pickup=pickup,payload_release=release)
    out = run(20.,**path)
    m = motor(out)
    assert out["payload_pickup"]["time_s"]==1.3 and out["payload_release"]["time_s"]==4.
    assert out["samples_evaluated"]==15
    for key in ("motion_squared_torque_nm2_s","dwell_squared_torque_nm2_s","duration_s"):
        assert m["rms"][key]==pytest.approx(sum(r["rms"][key] for r in legs))
    assert m["motor_peak"]["headroom_nm"]==min(r["motor_peak"]["headroom_nm"] for r in legs)
    assert [r["payload_kg"] for r in m["rms"]["dwells"]]==[0,0,20,20,0,0]
    assert [r["signed_motor_torque_nm"] for r in m["rms"]["dwells"]]==pytest.approx(
            [h["signed_motor_torque_nm"] for leg in legs for h in leg["rms"]["dwells"]])
    assert [r["peak_time_s"] for r in out["speed_ratings"]["segments"]]==[.6,2.6,5.25]
    for bad in (2,3,True,0):
        with pytest.raises(ValueError): run(20.,**dict(path,payload_pickup=dict(pickup,waypoint_index=bad)))
    with pytest.raises(ValueError): run(20.,**{k:v for k,v in path.items() if k!="payload_release"})


def test_jaw_preload_resolves_rotated_normal_imbalance_and_equal_friction():
    import numpy as np
    from projects.manipulator.drive_mount_gravity import _parallel_jaw_demand, _parallel_jaw_inputs
    rot = np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
    def run(normal,preload):
        jaw = _parallel_jaw_inputs(dict(jaw_normal_tool=normal,friction_coefficient=.5,preload_per_jaw_n=preload))
        return _parallel_jaw_demand(np.array([-8.,6.,0.]),rot,jaw)
    r = run([3,0,0],11.)
    assert r["force_tool_n"]==pytest.approx([6,8,0])
    assert r["required_preload_per_jaw_n"]==11. and r["passes"]
    assert (r["normal_force_plus_n"],r["normal_force_minus_n"])==(14.,8.)
    flipped = run([-1,0,0],11.)
    assert (flipped["normal_force_plus_n"],flipped["normal_force_minus_n"])==(8.,14.)
    assert not run([3,0,0],math.nextafter(11.,0.))["passes"]
    for bad in (dict(jaw_normal_tool=[0]*3),dict(friction_coefficient=0.),dict(preload_per_jaw_n=-1.)):
        with pytest.raises(ValueError):
            _parallel_jaw_inputs(dict(dict(jaw_normal_tool=[1,0,0],friction_coefficient=.4),**bad))


def test_grasp_screen_only_assesses_payload_between_handoffs():
    rows,masses,names = study_inputs()
    for r in rows:
        r.update(ratio=10.,blocked_output_transfer_factor=.9,motor_torque_rating_nm=10.,output_torque_rating_nm=100.)
    poses = {"a":[0]*6,"b":[0,.3,-.7,0,.1,0],"c":[0,-.5,.2,0,.3,0]}
    jaw = dict(jaw_normal_tool=[1,0,0],friction_coefficient=.4,preload_per_jaw_n=5.)
    def run(kg,**path):
        load = dict(payload_kg=kg,payload_com_m=[.06,.1,.01],tool_mass_kg=1.,tool_com_m=[0,0,0],
                    static_holding_path=dict(parallel_jaw_grasp=jaw,intervals_per_segment=4,**path))
        return drive_mount_gravity(rows,masses,poses,static_loads=load)["static_holding"]["static_holding_path"]["parallel_jaw_grasp"]
    motion = dict(waypoints=["a","b","c","a"],segment_durations_s=[.1,1.5,.1],
                  payload_pickup=dict(waypoint_index=1,pre_pickup_dwell_s=.2,post_pickup_dwell_s=.3),
                  payload_release=dict(waypoint_index=2,pre_release_dwell_s=.1,post_release_dwell_s=.2))
    joined = run(4,**motion)
    transfer = run(4,waypoints=["b","c"],segment_durations_s=[1.5])
    assert joined["loaded_samples_assessed"]==5 and not joined["passes"]
    a,b = joined["worst_demand"],transfer["worst_demand"]
    assert a["segment_index"]==1 and a["payload_kg"]==4.
    assert a["required_preload_per_jaw_n"]==b["required_preload_per_jaw_n"]
    assert a["time_s"]==pytest.approx(.6+b["time_s"] if b["fraction"]>0 else .3)
    assert run(0,**motion)["passes"] is None
    with pytest.raises(ValueError): run(2,waypoints=["a","b"])


def test_separated_jaws_reconstruct_wrench_and_expose_unresisted_twist():
    import numpy as np
    from projects.manipulator.drive_mount_gravity import _parallel_jaw_inputs,_parallel_jaw_demand
    spec = dict(jaw_normal_tool=[1,0,0],friction_coefficient=.5,preload_per_jaw_n=22.,
                contact_spacing_m=.2,contact_midpoint_tool_m=[0,0,0])
    force = np.array([6.,8.,0.])
    def run(center):
        return _parallel_jaw_demand(force,np.eye(3),_parallel_jaw_inputs(spec),center)
    r = run([.05,0,0])
    # A positive z moment requires greater +y load at the positive-x contact (minus-normal jaw).
    assert r["tangential_force_plus_tool_n"]==pytest.approx([0,2.,0])
    assert r["tangential_force_minus_tool_n"]==pytest.approx([0,6.,0])
    assert r["required_preload_per_jaw_n"]==15 and r["passes"]
    r = run([.05,0,.02])
    fplus = np.asarray(r["tangential_force_plus_tool_n"])+np.array([r["normal_force_plus_n"],0,0])
    fminus = np.asarray(r["tangential_force_minus_tool_n"])-np.array([r["normal_force_minus_n"],0,0])
    moment = np.cross([-.1,0,0],fplus)+np.cross([.1,0,0],fminus)
    assert fplus+fminus==pytest.approx(force)
    assert np.asarray(r["required_moment_tool_nm"])-moment==pytest.approx([-.16,0,0])
    assert r["unresisted_torsion_nm"]==pytest.approx(-.16)
    assert r["friction_passes"] and not r["moment_passes"] and not r["passes"]
    del spec["preload_per_jaw_n"]
    assert run([0,0,0])["passes"] is None and run([.05,0,.02])["passes"] is False
    for change in (dict(contact_spacing_m=0.),dict(contact_midpoint_tool_m=[0,0]),dict(contact_spacing_m=None)):
        with pytest.raises(ValueError): _parallel_jaw_inputs(dict(spec,**change))


def test_soft_pad_shared_friction_budget_radius_replay_and_saturation():
    import numpy as np
    from projects.manipulator.drive_mount_gravity import _parallel_jaw_demand,_parallel_jaw_inputs
    spec = dict(jaw_normal_tool=[1,0,0],friction_coefficient=.5,preload_per_jaw_n=20,
                contact_spacing_m=.1,contact_midpoint_tool_m=[0,0,0],soft_finger_pad_radius_m=.02)
    def run(center,**change):
        return _parallel_jaw_demand(np.array([0.,10.,0.]),np.eye(3),_parallel_jaw_inputs(dict(spec,**change)),center)
    r = run([0,0,.02])
    assert r["friction_passes"] and not r["moment_passes"] and not r["pad"]["passes"]
    pad = r["pad"]
    assert pad["remaining_plus_n"]==pad["remaining_minus_n"]==5
    assert pad["torsion_capacity_nm"]==pytest.approx(2*.02*10/3)
    assert abs(r["unresisted_torsion_nm"])==pytest.approx(.2)
    size = pad["required_pad_radius_m"]
    assert size==pytest.approx(.03)
    assert run([0,0,.02],soft_finger_pad_radius_m=size)["pad"]["passes"]
    assert not run([0,0,.02],soft_finger_pad_radius_m=math.nextafter(size,0.))["pad"]["passes"]
    assert run([0,0,.02],preload_per_jaw_n=10)["pad"]["required_pad_radius_m"] is None
    assert run([0,0,0],preload_per_jaw_n=10)["pad"]["required_pad_radius_m"]==0.
    assert run([0,0,0],preload_per_jaw_n=9)["pad"]["status"]=="tangential_or_normal_overload"
    for change in (dict(soft_finger_pad_radius_m=0),dict(soft_finger_pad_radius_m=math.inf),dict(preload_per_jaw_n=None)):
        with pytest.raises(ValueError): _parallel_jaw_inputs(dict(spec,**change))


def test_soft_pad_pressure_per_side_governs_radius_and_preserves_impossible_grasp():
    import numpy as np
    from projects.manipulator.drive_mount_gravity import _parallel_jaw_demand,_parallel_jaw_inputs
    spec = dict(jaw_normal_tool=[1,0,0],friction_coefficient=.5,preload_per_jaw_n=20,
                contact_spacing_m=.1,contact_midpoint_tool_m=[0,0,0],soft_finger_pad_radius_m=.02,
                max_mean_pad_pressure_pa=1e4)
    def run(force,**change):
        return _parallel_jaw_demand(np.asarray(force,dtype=float),np.eye(3),
                                    _parallel_jaw_inputs(dict(spec,**change)),[0,0,0])["pad"]
    r = run([8,0,0])
    assert r["status"]=="mean_pressure_exceeded" and not r["passes"]
    assert r["pressure_by_side"]["plus"]["mean_pressure_pa"]==pytest.approx(24/(math.pi*.02**2))
    assert r["pressure_by_side"]["minus"]["mean_pressure_pa"]==pytest.approx(16/(math.pi*.02**2))
    assert r["governing_radius_criteria"]==["pressure_plus"]
    assert run([-8,0,0])["governing_radius_criteria"]==["pressure_minus"]
    assert set(run([0,0,0])["governing_radius_criteria"])=={"pressure_minus","pressure_plus"}
    radius = r["required_pad_radius_m"]
    assert run([8,0,0],soft_finger_pad_radius_m=radius)["passes"]
    assert not run([8,0,0],soft_finger_pad_radius_m=math.nextafter(radius,0.))["passes"]
    assert run([0,60,0])["required_pad_radius_m"] is None
    for value in (0,True,-1,math.nan):
        with pytest.raises(ValueError): _parallel_jaw_inputs(dict(spec,max_mean_pad_pressure_pa=value))


def test_constant_pad_preload_bounds_replay_torsion_pressure_and_empty_interval():
    import numpy as np
    from projects.manipulator.drive_mount_gravity import _parallel_jaw_demand,_parallel_jaw_inputs
    spec = dict(jaw_normal_tool=[1,0,0],friction_coefficient=.5,preload_per_jaw_n=10,
                contact_spacing_m=.1,contact_midpoint_tool_m=[0,0,0],soft_finger_pad_radius_m=.02,
                max_mean_pad_pressure_pa=1e5)
    def run(**change):
        return _parallel_jaw_demand(np.array([0.,10.,0.]),np.eye(3),
                                    _parallel_jaw_inputs(dict(spec,**change)),[0,0,.02])["pad"]
    b = run()["preload_bounds"]
    # Each contact transmits 5 N in shear. The 0.2 Nm twist needs 15 N more total friction reserve.
    assert b["lower_n"]==pytest.approx(25.) and b["lower_criteria"]==["coupled_torsion"]
    assert b["upper_n"]==pytest.approx(1e5*math.pi*.02**2)
    assert set(b["upper_criteria"])=={"pressure_plus","pressure_minus"}
    for boundary in ("lower_n","upper_n"):
        assert run(preload_per_jaw_n=b[boundary])["passes"]
    assert not run(preload_per_jaw_n=math.nextafter(b["lower_n"],0.))["passes"]
    assert not run(preload_per_jaw_n=math.nextafter(b["upper_n"],math.inf))["passes"]
    empty = run(max_mean_pad_pressure_pa=1e4)["preload_bounds"]
    assert empty["lower_n"]>empty["upper_n"]


def test_preload_command_tolerance_bounds_midpoint_and_replay():
    from fractions import Fraction
    from projects.manipulator.drive_mount_gravity import _preload_command_range,_parallel_jaw_inputs
    def check(lo,hi,e,c):
        return _preload_command_range(lo,hi,e,c)
    assert check(None,None,0,5)["status"]=="unassessed"
    assert check(8,7,0,7)["status"]=="infeasible_preload"
    assert check(3,7,2,5)["specified_command_passes"]
    assert check(3,7,2,5.1)["specified_command_passes"] is False
    assert check(3,7,2.1,5)["status"]=="infeasible_tracking"
    assert check(3,7,0,3)["specified_command_error_capacity_n"]==0
    r = check(1.,2.,.1,1.4)
    assert r["midpoint_command_n"]==1.5 and r["maximum_symmetric_error_n"]==.5
    lo,hi = r["minimum_command_per_jaw_n"],r["maximum_command_per_jaw_n"]
    assert Fraction(lo)-Fraction(.1)>=1 and Fraction(hi)+Fraction(.1)<=2
    assert Fraction(math.nextafter(lo,0))-Fraction(.1)<1 and Fraction(math.nextafter(hi,3))+Fraction(.1)>2
    spec = dict(jaw_normal_tool=[1,0,0],friction_coefficient=.5,preload_per_jaw_n=20,contact_spacing_m=.1,
                contact_midpoint_tool_m=[0,0,0],soft_finger_pad_radius_m=.02,max_mean_pad_pressure_pa=1e5)
    for bad in (-1,True,None,math.nan):
        with pytest.raises(ValueError): _parallel_jaw_inputs(dict(spec,preload_tolerance_n=bad))


def test_preload_controller_decimal_grid_selects_midpoint_or_lower_tie():
    from projects.manipulator.drive_mount_gravity import _preload_command_range,_preload_command_grid
    def run(low,high,err,step,cmd):
        return _preload_command_grid(_preload_command_range(low,high,err,cmd),step,cmd)
    tie = run(.1,.4,0,.1,.3)
    assert (tie["minimum_index"],tie["maximum_index"],tie["recommended_index"])==(1,4,2)
    assert tie["specified_command_passes"] and tie["residual_margin_n"]==.1
    assert not run(.1,.4,0,.1,.1+.2)["specified_command_on_grid"]
    assert run(0,100,10,10,5)["specified_command_passes"] is False
    assert run(0,100,10,10,0)["specified_command_on_grid"]
    assert run(0,100,10,10,50)["residual_margin_n"]==40
    assert run(0,100,10,10,50)["recommended_command_decimal_n"]=="50"
    assert run(1,2,.5,1,1)["status"]=="no_grid_command"
    assert run(4,2,0,1,3)["status"]=="infeasible_preload"
    assert run(None,None,0,1,3)["specified_command_passes"] is None
    assert run(1,2,0,1e-18,1)["maximum_index"]==2*10**18


def test_actual_jaw_force_ceiling_controls_preload_and_cannot_be_fixed_by_pad_radius():
    import numpy as np
    from projects.manipulator.drive_mount_gravity import _parallel_jaw_demand,_parallel_jaw_inputs,_preload_command_range,_preload_command_grid
    spec = dict(jaw_normal_tool=[1,0,0],friction_coefficient=.5,preload_per_jaw_n=20,
                contact_spacing_m=.1,contact_midpoint_tool_m=[0,0,0],soft_finger_pad_radius_m=.02,
                max_mean_pad_pressure_pa=1e7,max_jaw_force_n=24.)
    def run(force,**change):
        return _parallel_jaw_demand(np.array([force,0.,0.]),np.eye(3),_parallel_jaw_inputs(dict(spec,**change)),[0,0,0])["pad"]
    r = run(8.)
    assert r["passes"] and r["force_by_side"]["plus"]["headroom_n"]==0.
    bounds = r["preload_bounds"]
    assert bounds["upper_n"]==20 and bounds["upper_criteria"]==["jaw_force_plus"]
    assert run(-8.)["preload_bounds"]["upper_criteria"]==["jaw_force_minus"]
    r = run(8.,max_jaw_force_n=math.nextafter(24.,0.),soft_finger_pad_radius_m=.2)
    assert not r["passes"] and r["required_pad_radius_m"] is None and r["status"]=="jaw_force_exceeded"
    track = _preload_command_range(bounds["lower_n"],bounds["upper_n"],2,20)
    assert track["maximum_command_per_jaw_n"]==18.
    assert _preload_command_grid(track,5,20)["maximum_index"]==3
    for cap in (True,-1.,math.inf):
        with pytest.raises(ValueError): _parallel_jaw_inputs(dict(spec,max_jaw_force_n=cap))


def test_opposed_screw_motor_sums_both_contacts_and_bounds_steady_preload():
    import numpy as np
    from projects.manipulator.drive_mount_gravity import _parallel_jaw_inputs,_parallel_jaw_demand
    drive = dict(lead_per_jaw_m_per_rev=math.tau/1024,motor_to_screw_ratio=4,closing_efficiency=.5,motor_torque_limit_nm=.125)
    spec = dict(jaw_normal_tool=[1,0,0],friction_coefficient=.5,preload_per_jaw_n=128.,
                contact_spacing_m=.1,contact_midpoint_tool_m=[0,0,0],soft_finger_pad_radius_m=.02,
                max_mean_pad_pressure_pa=1e7,opposed_screw_drive=drive)
    jaw = _parallel_jaw_inputs(spec)
    for axial in (-12.,12.):
        r = _parallel_jaw_demand(np.array([axial,0.,0.]),np.eye(3),jaw,[0,0,0])
        s = jaw[8][1]
        assert s["required_motor_closing_torque_nm"]==.125
        assert s["passes"] and r["pad"]["passes"]
        output_work = (r["normal_force_plus_n"]+r["normal_force_minus_n"])*drive["lead_per_jaw_m_per_rev"]
        assert s["required_motor_closing_torque_nm"]*math.tau*4*.5==pytest.approx(output_work)
        assert r["pad"]["preload_bounds"]["upper_criteria"]==["screw_motor_torque"]
        assert r["pad"]["preload_bounds"]["upper_n"]==128.
    overload = _parallel_jaw_inputs(dict(spec,preload_per_jaw_n=math.nextafter(128.,math.inf)))
    r = _parallel_jaw_demand(np.array([12.,0.,0.]),np.eye(3),overload,[0,0,0])
    assert r["pad"]["required_pad_radius_m"] is None and not r["pad"]["passes"]
    for bad in (dict(closing_efficiency=0.),dict(motor_to_screw_ratio=-1.),dict(lead_per_jaw_m_per_rev=True),dict(motor_torque_limit_nm=-1.)):
        with pytest.raises(ValueError): _parallel_jaw_inputs(dict(spec,opposed_screw_drive=dict(drive,**bad)))


def test_opposed_screw_rest_to_rest_gap_timing_shape_boundary_and_disabled_axes():
    from projects.manipulator.drive_mount_gravity import _screw_free_approach
    def run(gap,budget,speed=2.,accel=4.):
        return _screw_free_approach(dict(lead_per_jaw_m_per_rev=math.pi,motor_to_screw_ratio=1.,
                free_approach=dict(gap_reduction_m=gap,time_budget_s=budget,motor_max_speed_rad_s=speed,
                                   motor_max_acceleration_rad_s2=accel)))
    tri = run(.25,.5)
    assert tri["profile"]=="triangular" and tri["passes"] and tri["peak_speed_rad_s"]==1.
    switch = run(1.,1.)
    assert switch["profile"]=="triangular" and switch["cruise_time_s"]==0. and switch["passes"]
    trap = run(3.,2.)
    assert trap["profile"]=="trapezoidal" and trap["passes"] and trap["acceleration_time_s"]==.5
    assert trap["cruise_time_s"]==1. and trap["minimum_time_s"]==2.
    assert not run(3.,math.nextafter(2.,0.))["passes"]
    assert run(0.,0.,0.,0.)["passes"] and not run(1.,100.,0.,4.)["feasible"]
    assert not run(1.,100.,2.,0.)["passes"]
    t = run(.3,2.)["minimum_time_s"]
    assert run(.3,t)["passes"] and not run(.3,math.nextafter(t,0.))["passes"]
    for bad in (-.1,True,math.inf):
        with pytest.raises(ValueError): run(bad,1.)


def test_opposed_screw_ready_deadline_serial_ramp_settle_and_separate_approach_budget():
    from projects.manipulator.drive_mount_gravity import _screw_free_approach
    def run(gap=1.,rate=100.,preload=20.,settle=.3,deadline=1.5,accel=4.):
        return _screw_free_approach(dict(lead_per_jaw_m_per_rev=math.pi,motor_to_screw_ratio=1.,
                    free_approach=dict(gap_reduction_m=gap,time_budget_s=.4,motor_max_speed_rad_s=2.,
                        motor_max_acceleration_rad_s2=accel,force_buildup=dict(mean_preload_ramp_n_s=rate,
                        settling_allowance_s=settle,ready_deadline_s=deadline))),preload)
    plan = run()
    assert not plan["passes"] and plan["force_buildup"]["passes"]
    assert plan["force_buildup"]["minimum_ready_time_s"]==1.5
    assert not run(deadline=math.nextafter(1.5,0.))["force_buildup"]["passes"]
    assert run(gap=3.)["force_buildup"]["minimum_ready_time_s"]==2.5
    assert run(rate=0.)["force_buildup"]["status"]=="preload_ramp_unavailable"
    assert run(accel=0.)["force_buildup"]["status"]=="approach_infeasible"
    assert run(gap=0.,preload=0.,rate=0.,settle=0.,deadline=0.)["force_buildup"]["passes"]
    for invalid in (-1.,True,math.nan):
        with pytest.raises(ValueError): run(rate=invalid)


def test_ready_grid_matches_independent_forward_replay_and_approach_deadline_gate():
    from projects.manipulator.drive_mount_gravity import _screw_free_approach,_ready_command_selection,_preload_command_grid,_preload_command_range
    tracking = _preload_command_range(0,100,2,50)
    grid = _preload_command_grid(tracking,2,50)
    def run(gap,budget,deadline,rate):
        drive = dict(lead_per_jaw_m_per_rev=math.pi,motor_to_screw_ratio=1.,free_approach=dict(gap_reduction_m=gap,
                    time_budget_s=budget,motor_max_speed_rad_s=2,motor_max_acceleration_rad_s2=4,
                    force_buildup=dict(mean_preload_ramp_n_s=rate,settling_allowance_s=.25,ready_deadline_s=deadline)))
        plan = _screw_free_approach(drive,50)
        result = _ready_command_selection(grid,drive,plan)
        passing = [k for k in range(1,50) if plan["passes"] and _screw_free_approach(drive,2*k)["force_buildup"]["passes"]]
        if passing:
            assert (result["minimum_index"],result["maximum_index"])==(min(passing),max(passing))
            desired = min(passing,key=lambda k:(abs(k-grid["recommended_index"]),k))
            assert result["recommended_index"]==desired
            assert result["specified_command_passes"]==(25 in passing)
        else:
            assert result["recommended_index"] is None and not result["specified_command_passes"]
        return result
    assert run(.25,.5,1.75,10)["recommended_command_n"]==10
    assert run(3,2,6.25,10)["recommended_command_n"]==40
    assert run(.25,.49,5,20)["status"]=="approach_budget_exceeded"
    assert run(0,0,.25,0)["status"]=="no_ready_command"


def test_ready_selection_uses_delay_and_ramp_shortfall_without_altering_nominal():
    from projects.manipulator.drive_mount_gravity import _screw_free_approach,_ready_command_selection,_preload_command_grid,_preload_command_range
    grid = _preload_command_grid(_preload_command_range(0,20,0,10),2,10)
    spec = dict(gap_reduction_m=0,time_budget_s=0,motor_max_speed_rad_s=0,motor_max_acceleration_rad_s2=0,
                force_buildup=dict(mean_preload_ramp_n_s=10,settling_allowance_s=0,ready_deadline_s=1.,
                                   controller_delay_s=.25,ramp_rate_shortfall_fraction=.2))
    drive = dict(lead_per_jaw_m_per_rev=.002,motor_to_screw_ratio=2,free_approach=spec)
    def evaluate():
        approach = _screw_free_approach(drive,10)
        return approach["force_buildup"],_ready_command_selection(grid,drive,approach)
    ready,choices = evaluate()
    assert ready["passes"] and not ready["worst_case"]["passes"]
    assert choices["nominal_selection"]["recommended_index"]==5
    # Binary float 0.2 slightly exceeds exactly 1/5. At 6 N the exact worst deadline is just above 1 second.
    assert choices["maximum_index"]==2 and choices["minimum_ready_time_s"]==pytest.approx(.75)
    for k in range(11):
        actual = _screw_free_approach(drive,2*k)["force_buildup"]["worst_case"]
        assert actual["passes"]==(k<=choices["maximum_index"])
    spec["force_buildup"]["ramp_rate_shortfall_fraction"]=1.
    ready,choices = evaluate()
    assert ready["worst_case"]["status"]=="preload_ramp_unavailable" and choices["maximum_index"]==0
    spec["force_buildup"].update(controller_delay_s=0,ramp_rate_shortfall_fraction=0)
    assert evaluate()[1]["maximum_index"]==5
    for bad in (dict(controller_delay_s=-1),dict(ramp_rate_shortfall_fraction=1.01),dict(controller_delay_s=True)):
        with pytest.raises(ValueError):
            _screw_free_approach(dict(drive,free_approach=dict(spec,force_buildup=dict(spec["force_buildup"],**bad))),10)


def test_additional_controller_delay_at_chosen_and_weakest_grid_commands():
    from projects.manipulator.drive_mount_gravity import _screw_free_approach,_ready_command_selection,_preload_command_grid,_preload_command_range
    grid = _preload_command_grid(_preload_command_range(2,10,0,6),2,6)
    spec = dict(gap_reduction_m=1,time_budget_s=1,motor_max_speed_rad_s=2,motor_max_acceleration_rad_s2=4,
                force_buildup=dict(mean_preload_ramp_n_s=8,settling_allowance_s=.25,ready_deadline_s=4,
                                   controller_delay_s=.25,ramp_rate_shortfall_fraction=.5))
    drive = dict(lead_per_jaw_m_per_rev=math.pi,motor_to_screw_ratio=1,free_approach=spec)
    def selection():
        return _ready_command_selection(grid,drive,_screw_free_approach(drive,6))["additional_controller_delay"]
    limits = selection()
    assert limits["chosen"]==dict(index=3,command_n=6,maximum_additional_delay_s=1.)
    assert limits["weakest"]==dict(index=1,command_n=2,maximum_additional_delay_s=2.)
    spec["force_buildup"]["ready_deadline_s"]=2.
    assert selection()["chosen"]["maximum_additional_delay_s"]==0.
    spec["time_budget_s"]=0.
    assert selection()==dict(chosen=None,weakest=None)


def test_inverse_ramp_rate_with_slow_current_rate_and_robust_boundary_replay():
    from projects.manipulator.drive_mount_gravity import _ready_command_selection,_screw_free_approach,_preload_command_range,_preload_command_grid
    grid = _preload_command_grid(_preload_command_range(2,10,0,6),2,6)
    buildup = dict(mean_preload_ramp_n_s=1,settling_allowance_s=.25,controller_delay_s=.25,
                   ramp_rate_shortfall_fraction=.25,ready_deadline_s=2.)
    drive = dict(lead_per_jaw_m_per_rev=math.pi,motor_to_screw_ratio=1.,free_approach=dict(gap_reduction_m=1,
               time_budget_s=1.,motor_max_speed_rad_s=2.,motor_max_acceleration_rad_s2=4.,force_buildup=buildup))
    def run():
        return _ready_command_selection(grid,drive,_screw_free_approach(drive,6))
    selection = run()
    assert selection["status"]=="no_ready_command"
    limits = selection["minimum_nominal_ramp_rate"]
    assert limits["mechanically_preferred"]["minimum_nominal_ramp_n_s"]==16.
    for row in limits.values():
        assert not row["current_rate_passes"]
        rate = row["minimum_nominal_ramp_n_s"]
        buildup["mean_preload_ramp_n_s"]=rate
        assert _screw_free_approach(drive,row["command_n"])["force_buildup"]["worst_case"]["passes"]
        buildup["mean_preload_ramp_n_s"]=math.nextafter(rate,0.)
        assert not _screw_free_approach(drive,row["command_n"])["force_buildup"]["worst_case"]["passes"]
    buildup["ramp_rate_shortfall_fraction"]=1.
    assert run()["minimum_nominal_ramp_rate"]["weakest_mechanical"]["status"]=="no_finite_rate"


def test_free_approach_motor_torque_bound_flows_through_ready_grid_and_inverse():
    from projects.manipulator.drive_mount_gravity import _screw_free_approach,_ready_command_selection,_preload_command_grid,_preload_command_range
    grid = _preload_command_grid(_preload_command_range(2,10,0,6),2,6)
    limits = dict(equivalent_inertia_kg_m2=.5,drag_torque_nm=.25,available_dynamic_torque_nm=.75)
    spec = dict(gap_reduction_m=1.,time_budget_s=3.,motor_max_speed_rad_s=2.,motor_max_acceleration_rad_s2=4.,
                motor_dynamics=limits,force_buildup=dict(mean_preload_ramp_n_s=4,settling_allowance_s=0,ready_deadline_s=3.))
    drive = dict(lead_per_jaw_m_per_rev=math.pi,motor_to_screw_ratio=1,free_approach=spec)
    plan = _screw_free_approach(drive,6)
    assert plan["motor_dynamics"]["effective_acceleration_rad_s2"]==1. and plan["minimum_time_s"]==2.
    choice = _ready_command_selection(grid,drive,plan)
    assert choice["recommended_command_n"]==4
    assert choice["minimum_nominal_ramp_rate"]["mechanically_preferred"]["minimum_nominal_ramp_n_s"]==6
    assert choice["additional_controller_delay"]["weakest"]["maximum_additional_delay_s"]==.5
    limits["available_dynamic_torque_nm"]=.25
    assert not _screw_free_approach(drive,6)["feasible"]
    limits["equivalent_inertia_kg_m2"]=0
    assert _screw_free_approach(drive,6)["minimum_time_s"]==1.
    limits["available_dynamic_torque_nm"]=.1
    assert not _screw_free_approach(drive,6)["feasible"]
    limits["drag_torque_nm"]=-1
    with pytest.raises(ValueError): _screw_free_approach(drive,6)


def test_inverse_approach_torque_recovers_underpowered_motor_and_replays_one_ulp():
    from projects.manipulator.drive_mount_gravity import _screw_free_approach,_ready_command_selection,_preload_command_grid,_preload_command_range
    grid = _preload_command_grid(_preload_command_range(2,6,0,4),2,4)
    dyn = dict(equivalent_inertia_kg_m2=.5,drag_torque_nm=.25,available_dynamic_torque_nm=.1)
    limits = dict(mean_preload_ramp_n_s=10.,settling_allowance_s=.1,controller_delay_s=.05,ramp_rate_shortfall_fraction=.1,ready_deadline_s=2.5)
    spec = dict(gap_reduction_m=1.,time_budget_s=2.,motor_max_speed_rad_s=2.,motor_max_acceleration_rad_s2=10.,
                motor_dynamics=dyn,force_buildup=limits)
    drive = dict(lead_per_jaw_m_per_rev=math.pi,motor_to_screw_ratio=1.,free_approach=spec)
    for gap in (1.,3.):
        spec["gap_reduction_m"]=gap
        dyn["available_dynamic_torque_nm"]=.1
        inv = _ready_command_selection(grid,drive,_screw_free_approach(drive,4))["minimum_dynamic_motor_torque"]
        for row in inv.values():
            assert not row["current_rating_passes"]
            torque = row["minimum_dynamic_motor_torque_nm"]
            for value,expected in [(torque,True),(math.nextafter(torque,0.),False)]:
                dyn["available_dynamic_torque_nm"]=value
                p = _screw_free_approach(drive,row["command_n"])
                assert (p["passes"] and p["force_buildup"]["worst_case"]["passes"])==expected
    spec["motor_max_speed_rad_s"]=1.
    assert _ready_command_selection(grid,drive,_screw_free_approach(drive,4))["minimum_dynamic_motor_torque"]["weakest_mechanical"]["status"]=="speed_limit"


def test_approach_inertia_capacity_rounds_down_and_replays_both_deadlines():
    from projects.manipulator.drive_mount_gravity import _ready_command_selection,_screw_free_approach,_preload_command_grid,_preload_command_range
    grid = _preload_command_grid(_preload_command_range(2,6,0,4),2,4)
    dyn = dict(equivalent_inertia_kg_m2=3.,drag_torque_nm=.2,available_dynamic_torque_nm=.91)
    spec = dict(gap_reduction_m=1.,time_budget_s=2.,motor_max_speed_rad_s=2.,motor_max_acceleration_rad_s2=10.,
                motor_dynamics=dyn,force_buildup=dict(mean_preload_ramp_n_s=10.,settling_allowance_s=.1,
                    controller_delay_s=.05,ramp_rate_shortfall_fraction=.1,ready_deadline_s=2.4))
    drive = dict(lead_per_jaw_m_per_rev=math.pi,motor_to_screw_ratio=1.,free_approach=spec)
    def capacity():
        result = _ready_command_selection(grid,drive,_screw_free_approach(drive,4))
        return result["minimum_dynamic_motor_torque"]["mechanically_preferred"]["inertia_capacity"]
    for gap in (1.,3.):
        spec["gap_reduction_m"]=gap
        dyn["equivalent_inertia_kg_m2"]=3.
        row = capacity()
        limit = row["maximum_equivalent_inertia_kg_m2"]
        assert not row["specified_inertia_passes"] and row["headroom_kg_m2"]==limit-3.
        for j,expected in ((limit,True),(math.nextafter(limit,math.inf),False)):
            dyn["equivalent_inertia_kg_m2"]=j
            p = _screw_free_approach(drive,4)
            assert (p["passes"] and p["force_buildup"]["worst_case"]["passes"])==expected
    dyn["available_dynamic_torque_nm"]=.1
    assert capacity()["status"]=="drag_exceeds_rating"
    spec["gap_reduction_m"]=0.
    assert capacity()["status"]=="unbounded"


def test_component_inertia_reflection_matches_energy_and_scalar_inverse():
    from projects.manipulator.drive_mount_gravity import _screw_free_approach,_ready_command_selection,_preload_command_grid,_preload_command_range
    parts = dict(motor_rotor_inertia_kg_m2=.125,screw_inertia_kg_m2=.75,moving_mass_per_jaw_kg=.5)
    dynamics = dict(inertia_components=parts,drag_torque_nm=.1,available_dynamic_torque_nm=1.)
    spec = dict(gap_reduction_m=.5,time_budget_s=3.,motor_max_speed_rad_s=2.,motor_max_acceleration_rad_s2=5.,
                motor_dynamics=dynamics,force_buildup=dict(mean_preload_ramp_n_s=10.,settling_allowance_s=.1,ready_deadline_s=3.))
    drive = dict(lead_per_jaw_m_per_rev=math.pi,motor_to_screw_ratio=2.,free_approach=spec)
    grid = _preload_command_grid(_preload_command_range(2,10,0,4),2,4)
    derived = _screw_free_approach(drive,4)
    j = derived["motor_dynamics"]["equivalent_inertia_kg_m2"]
    # At 4 rad/s motor speed the screw rotates at 2 rad/s and each jaw travels at 1 m/s.
    assert .5*j*4**2==.5*.125*4**2+.5*.75*2**2+2*.5*.5*1**2
    report = _ready_command_selection(grid,drive,derived)
    dynamics["equivalent_inertia_kg_m2"] = j
    with pytest.raises(ValueError): _screw_free_approach(drive,4)
    del dynamics["inertia_components"]
    scalar = _screw_free_approach(drive,4)
    assert scalar["minimum_time_s"]==derived["minimum_time_s"]
    assert _ready_command_selection(grid,drive,scalar)==report


def test_uniform_screw_shaft_properties_and_explicit_inertia_replay():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties,_screw_free_approach
    shaft = dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850)
    p = _shaft_mass_properties(shaft)
    def solid(radius):
        mass = math.pi*radius**2*.3*7850
        return mass,mass*radius**2/2
    a,b = solid(.01),solid(.005)
    assert p["mass_kg"]==pytest.approx(a[0]-b[0])
    assert p["axial_inertia_kg_m2"]==pytest.approx(a[1]-b[1])
    assert _shaft_mass_properties(dict(shaft,inner_diameter_m=0))["axial_inertia_kg_m2"]==pytest.approx(a[1])
    parts = dict(screw_shaft=shaft,moving_mass_per_jaw_kg=.2,motor_rotor_inertia_kg_m2=.00007)
    drive = dict(lead_per_jaw_m_per_rev=.002,motor_to_screw_ratio=4,free_approach=dict(gap_reduction_m=.024,
        time_budget_s=1.1,motor_max_speed_rad_s=200,motor_max_acceleration_rad_s2=800,
        motor_dynamics=dict(inertia_components=parts,drag_torque_nm=.02,available_dynamic_torque_nm=.09)))
    derived = _screw_free_approach(drive)
    parts["screw_inertia_kg_m2"] = p["axial_inertia_kg_m2"]
    with pytest.raises(ValueError): _screw_free_approach(drive)
    del parts["screw_shaft"]
    assert derived["minimum_time_s"]==_screw_free_approach(drive)["minimum_time_s"]
    for bad in (dict(inner_diameter_m=.02),dict(inner_diameter_m=-.01),dict(length_m=0),dict(density_kg_m3=True)):
        with pytest.raises(ValueError): _shaft_mass_properties(dict(shaft,**bad))


def test_static_shaft_torsion_sign_absolute_limits_and_independent_wall_reference():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    shaft = dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850)
    def run(torque,stress,twist):
        return _shaft_mass_properties(dict(shaft,static_torsion=dict(torque_nm=torque,shear_modulus_pa=80e9,
                                    max_shear_stress_pa=stress,max_twist_rad=twist)))["static_torsion"]
    r=run(-10,10e6,.001)
    polar=math.pi*(.01**4-.005**4)/2
    assert r["peak_shear_stress_pa"]==pytest.approx(10*.01/polar)
    assert r["signed_twist_rad"]==pytest.approx(-3/(80e9*polar))
    assert r["shear_passes"] and not r["twist_passes"] and not r["passes"]
    assert run(10,1e6,1)["twist_passes"] and not run(10,1e6,1)["shear_passes"]
    assert run(0,0,0)["passes"]
    with pytest.raises(ValueError): run(1,-1,1)


def test_shaft_screen_preserves_independent_timing_and_twist_failures():
    import json
    from pathlib import Path
    from scripts.check_transfer_holding import shaft_screen

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    report = shaft_screen(data)
    assert report==json.loads((data/"offset-grip-transfer-torsion.json").read_text())
    rows = report["rows"]
    assert [r["bore_mm"] for r in rows if r["combined_pass"]]==[12]
    assert rows[2]["ready_s"] is None and rows[2]["torsion"]["passes"]
    assert rows[-1]["ready_s"]<1.354 and not rows[-1]["torsion"]["twist_passes"]


def test_shaft_center_bending_and_combined_surface_stress():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    geometry = dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850)
    bending = dict(center_load_n=-100,young_modulus_pa=200e9,max_stress_pa=13e6,max_deflection_m=.00015)
    def run(**options):
        return _shaft_mass_properties(dict(geometry,static_bending=bending,**options))["static_bending"]
    row=run()
    inertia=math.pi*(.01**4-.005**4)/4
    assert row["signed_center_deflection_m"]==pytest.approx(-100*.3**3/(48*200e9*inertia))
    assert row["peak_bending_stress_pa"]==pytest.approx(7.5*.01/inertia)
    assert row["passes"] and row["stress_criterion"]=="bending"
    torsion=dict(torque_nm=10,shear_modulus_pa=80e9,max_shear_stress_pa=10e6,max_twist_rad=.01)
    both=run(static_torsion=torsion)
    assert both["governing_stress_pa"]==pytest.approx(math.hypot(row["peak_bending_stress_pa"],math.sqrt(3)*10*.01/(2*inertia)))
    assert not both["stress_passes"] and both["deflection_passes"]
    bending["max_deflection_m"]=0.
    assert not run()["passes"]
    bending["young_modulus_pa"]=-1
    with pytest.raises(ValueError): run()


def test_bore_tolerance_endpoints_replay_structure_and_shaft_mass():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    shaft = dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850,
                 static_bending=dict(center_load_n=-100,young_modulus_pa=200e9,max_stress_pa=10.3e6,max_deflection_m=.00015),
                 static_torsion=dict(torque_nm=0,shear_modulus_pa=80e9,max_shear_stress_pa=1e6,max_twist_rad=.01))
    report = _shaft_mass_properties(dict(shaft,inner_diameter_limits_m=[.008,.012]))["bore_tolerance"]
    assert not report["structural_passes"]
    for key,d,passed in (("minimum",.008,True),("maximum",.012,False)):
        expected = _shaft_mass_properties(dict(shaft,inner_diameter_m=d))
        case = report["endpoints"][key]
        assert {k:case[k] for k in expected}==expected and case["structural_passes"] is passed
    lo,hi = report["endpoints"].values()
    assert lo["axial_inertia_kg_m2"]>hi["axial_inertia_kg_m2"] and lo["mass_kg"]>hi["mass_kg"]
    for bounds in ([.011,.012],[0,.02],[False,.01],[.012,.008]):
        with pytest.raises(ValueError): _shaft_mass_properties(dict(shaft,inner_diameter_limits_m=bounds))


def test_bore_tolerance_timing_and_deflection_use_opposite_endpoints():
    import json
    from pathlib import Path
    rows = json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/offset-grip-transfer-tolerance.json").read_text())
    assert [r["combined_pass"] for r in rows]==[False,True,True,True,False]
    for row in rows:
        lo,hi = row["inputs"]["inner_diameter_limits_m"]
        inertia = 98e-6+(7850*.2*math.pi*(.018**4-lo**4)/32)/16+(.002/(8*math.pi))**2
        deflection = 100*.2**3/(48*200e9*math.pi*(.018**4-hi**4)/64)
        assert inertia==pytest.approx(row["worst_inertia_kg_m2"],rel=1e-12)
        assert deflection==pytest.approx(row["worst_deflection_m"],rel=1e-12)
        assert row["timing_passes"]==(inertia<=row["inertia_limit_kg_m2"])
        assert row["structural_passes"]==(deflection<=20e-6)


def test_shaft_outer_bore_corner_controls_inertia_and_structure_at_opposite_corners():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    base = dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850,
                static_torsion=dict(torque_nm=-10.,shear_modulus_pa=80e9,max_shear_stress_pa=10e6,max_twist_rad=.003),
                static_bending=dict(center_load_n=100.,young_modulus_pa=200e9,max_stress_pa=16e6,max_deflection_m=.0001))
    case = _shaft_mass_properties(dict(base,outer_diameter_limits_m=[.019,.021],inner_diameter_limits_m=[.008,.012]))["diameter_tolerance"]
    for key,row in case["corners"].items():
        od = .019 if "outer_minimum" in key else .021
        bore = .008 if "inner_minimum" in key else .012
        replay = _shaft_mass_properties(dict(base,outer_diameter_m=od,inner_diameter_m=bore))
        assert row["axial_inertia_kg_m2"]==replay["axial_inertia_kg_m2"] and row["static_bending"]==replay["static_bending"]
    for metric,keys in case["governing_corners"].items():
        assert keys==["outer_maximum__inner_minimum" if metric=="axial_inertia_kg_m2" else "outer_minimum__inner_maximum"]
    assert len(_shaft_mass_properties(dict(base,outer_diameter_limits_m=[.019,.021]))["diameter_tolerance"]["corners"])==2
    with pytest.raises(ValueError): _shaft_mass_properties(dict(base,outer_diameter_limits_m=[.012,.021],inner_diameter_limits_m=[.008,.012]))


def test_independent_diameter_limits_reduce_jointly_eligible_bores():
    import json
    from pathlib import Path
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    rows = json.loads((data/"offset-grip-transfer-diameters.json").read_text())
    assert [r["combined_pass"] for r in rows]==[False,False,True,False,False]
    for row in rows:
        a,b = row["inputs"]["inner_diameter_limits_m"]
        c,d = row["inputs"]["outer_diameter_limits_m"]
        j = 98e-6+(7850*.2*math.pi*(d**4-a**4)/32)/16+(.002/(8*math.pi))**2
        displacement = 100*.2**3/(48*200e9*math.pi*(c**4-b**4)/64)
        assert j==pytest.approx(row["worst_inertia_kg_m2"],rel=1e-12)
        assert displacement==pytest.approx(row["worst_deflection_m"],rel=1e-12)


def test_compliant_shafts_supports_static_equilibrium_and_corner_displacement():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    geometry=dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850,
                  outer_diameter_limits_m=[.019,.021],inner_diameter_limits_m=[.008,.012])
    bending=dict(center_load_n=-100.,young_modulus_pa=200e9,max_stress_pa=50e6,max_deflection_m=.0001)
    def run():
        return _shaft_mass_properties(dict(geometry,static_bending=bending))
    base=run()
    bending["supports"]=dict(left_stiffness_n_m=1e6,right_stiffness_n_m=5e5,left_max_reaction_n=50,right_max_reaction_n=49)
    out=run()
    for key,case in out["diameter_tolerance"]["corners"].items():
        b=case["static_bending"]
        assert b["center_bending_moment_nm"]==base["diameter_tolerance"]["corners"][key]["static_bending"]["center_bending_moment_nm"]
        assert b["signed_center_settlement_m"]==pytest.approx(-75e-6)
        assert b["signed_center_deflection_m"]==pytest.approx(b["signed_beam_deflection_m"]-75e-6)
        assert b["supports"]["left"]["signed_reaction_on_shaft_n"]==50 and b["supports"]["left"]["passes"]
        assert not b["supports"]["right"]["passes"] and not case["structural_passes"]
    bending["center_load_n"]=100.
    assert run()["static_bending"]["signed_center_settlement_m"]==pytest.approx(75e-6)
    bending["supports"]["right_stiffness_n_m"]=0.
    with pytest.raises(ValueError): run()


def test_support_study_preserves_beam_displacement_across_mounts():
    import json
    from pathlib import Path
    from scripts.check_transfer_holding import support_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = support_study(data)
    assert result==json.loads((data/"offset-grip-transfer-supports.json").read_text())
    assert [r["combined_pass"] for r in result["rows"]]==[False,False,True,True,False,False,False]
    pair = [r["bending"] for r in result["rows"][-2:]]
    assert all(p["midpoint_deflection_passes"] and not p["deflection_passes"] for p in pair)
    assert sum(p["peak_span_displacement"]["span_fraction"] for p in pair)==pytest.approx(1.)
    assert len({r["bending"]["signed_beam_deflection_m"] for r in result["rows"]})==1


def test_peak_shaft_displacement_matches_shape_and_can_fail_with_midpoint_pass():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    geometry = dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850)
    b = dict(center_load_n=-100,young_modulus_pa=200e9,max_stress_pa=20e6,max_deflection_m=.000115,
             supports=dict(left_stiffness_n_m=1e6,right_stiffness_n_m=.5e6))
    def run():
        return _shaft_mass_properties(dict(geometry,static_bending=b))["static_bending"]
    row=run()
    peak=row["peak_span_displacement"]
    def shape(x):
        u=min(x,1-x)
        return -50e-6*(1-x)-100e-6*x+row["signed_beam_deflection_m"]*(3*u-4*u**3)
    x=peak["span_fraction"]
    assert .5<x<1 and shape(x)==pytest.approx(peak["signed_displacement_m"])
    assert peak["absolute_upper_bound_m"]>=max(abs(shape(i/1000)) for i in range(1001))
    assert row["midpoint_deflection_passes"] and not row["deflection_passes"]
    b["supports"]["right_stiffness_n_m"]=100.
    assert run()["peak_span_displacement"]["span_fraction"]==1.
    b["center_load_n"]=0
    assert run()["peak_span_displacement"]["absolute_upper_bound_m"]==0.


def test_inverse_shaft_support_stiffness_exact_boundary_and_unreachable_cases():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    geo=dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850)
    spec=dict(center_load_n=-100,young_modulus_pa=200e9,max_stress_pa=50e6,max_deflection_m=.000115,
              supports=dict(left_stiffness_n_m=1e6,right_stiffness_n_m=.5e6),size_support_stiffness=True)
    def run(s):
        return _shaft_mass_properties(dict(geo,static_bending=s))["static_bending"]
    result=run(spec)
    for key,sides in (("equal",["left","right"]),("adjust_left_fixed_right",["left"]),("adjust_right_fixed_left",["right"])):
        k=result["support_stiffness_sizing"][key]["minimum_stiffness_n_m"]
        for value,expected in ((k,True),(math.nextafter(k,0.),False)):
            supports=dict(spec["supports"],**{f"{side}_stiffness_n_m":value for side in sides})
            assert run(dict(spec,supports=supports,size_support_stiffness=False))["deflection_passes"]==expected
    empty=run(dict(spec,max_deflection_m=1e-9))["support_stiffness_sizing"]["equal"]
    assert empty["status"]=="infeasible_with_rigid_adjustable_support" and empty["minimum_stiffness_n_m"] is None
    assert run(dict(spec,center_load_n=0))["support_stiffness_sizing"]["equal"]["status"]=="any_positive_stiffness"


def test_support_stiffness_shortfall_replays_minima_including_diameter_corners():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    shaft=dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850,
               outer_diameter_limits_m=[.019,.021],inner_diameter_limits_m=[.008,.012])
    s=dict(left_stiffness_n_m=1e6,right_stiffness_n_m=.5e6)
    b=dict(center_load_n=-100,young_modulus_pa=200e9,max_stress_pa=50e6,max_deflection_m=.000135,supports=s)
    def run():
        return _shaft_mass_properties(dict(shaft,static_bending=b))["diameter_tolerance"]
    s.update(left_stiffness_shortfall_fraction=.125,right_stiffness_shortfall_fraction=.25)
    result=run()
    assert not result["structural_passes"]
    assert result["governing_corners"]["support_tolerance_peak_span_displacement_m"]==["outer_minimum__inner_maximum"]
    s.clear()
    s.update(left_stiffness_n_m=875000.,right_stiffness_n_m=375000.)
    for key,case in run()["corners"].items():
        robust=result["corners"][key]["static_bending"]["support_stiffness_tolerance"]
        assert robust["peak_span_displacement"]==case["static_bending"]["peak_span_displacement"]
        assert robust["passes"]==case["structural_passes"]
    for bad in (-.1,1.,True):
        s["left_stiffness_shortfall_fraction"]=bad
        with pytest.raises(ValueError): run()


def test_right_support_selection_under_five_percent_shortfall():
    import json
    from pathlib import Path
    from scripts.check_transfer_holding import support_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = support_study(data,shortfall=True)
    assert result == json.loads((data/"offset-grip-transfer-shortfall.json").read_text())
    assert all(r["bending"]["deflection_passes"] for r in result["rows"])
    assert [r["combined_pass"] for r in result["rows"]] == [False,False,True]


def test_nominal_support_sizing_replays_both_shortfalls_at_float_boundaries():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    shaft=dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850)
    supports=dict(left_stiffness_n_m=1e6,right_stiffness_n_m=.5e6,left_stiffness_shortfall_fraction=.125,
                  right_stiffness_shortfall_fraction=.25)
    spec=dict(center_load_n=-100,young_modulus_pa=200e9,max_stress_pa=30e6,max_deflection_m=.000135,supports=supports)
    def run(**opts):
        return _shaft_mass_properties(dict(shaft,static_bending=dict(spec,**opts)))["static_bending"]
    row=run(size_support_stiffness=True)
    for name,sides in (("equal",("left","right")),("adjust_left_fixed_right",("left",)),("adjust_right_fixed_left",("right",))):
        k=row["nominal_support_stiffness_sizing"][name]["minimum_nominal_stiffness_n_m"]
        for value,passed in ((k,True),(math.nextafter(k,0.),False)):
            updated=dict(supports,**{f"{side}_stiffness_n_m":value for side in sides})
            assert run(supports=updated)["support_stiffness_tolerance"]["passes"] is passed
    assert row["support_stiffness_sizing"]["equal"]["minimum_stiffness_n_m"]<row["nominal_support_stiffness_sizing"]["equal"]["minimum_nominal_stiffness_n_m"]


def test_shaft_deflection_reserve_matches_exact_dyadic_tighter_budget_across_corners():
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    shaft=dict(outer_diameter_m=.02,inner_diameter_m=.01,length_m=.3,density_kg_m3=7850,
               outer_diameter_limits_m=[.019,.021],inner_diameter_limits_m=[.008,.012])
    b=dict(center_load_n=-100.,young_modulus_pa=200e9,max_stress_pa=20e6,max_deflection_m=2**-12,
           size_support_stiffness=True,supports=dict(left_stiffness_n_m=1e6,right_stiffness_n_m=.5e6,
           left_stiffness_shortfall_fraction=.125,right_stiffness_shortfall_fraction=.25))
    def cases(**opts):
        return _shaft_mass_properties(dict(shaft,static_bending=dict(b,**opts)))["diameter_tolerance"]["corners"]
    tight=cases(max_deflection_m=2**-13)
    for key,v in cases(deflection_reserve_m=2**-13).items():
        row=v["static_bending"]
        assert row["deflection_budget"]["effective_limit_m"]==2**-13
        for field in ("midpoint_deflection_margin_m","peak_span_displacement","deflection_margin_m","support_stiffness_tolerance",
                      "nominal_support_stiffness_sizing","support_stiffness_sizing","passes"):
            assert row[field]==tight[key]["static_bending"][field]
    equal=cases(center_load_n=0,deflection_reserve_m=2**-12)
    assert all(c["static_bending"]["deflection_passes"] for c in equal.values())
    for bad in (-1.,True,2**-11,math.inf):
        with pytest.raises(ValueError): cases(deflection_reserve_m=bad)


def test_transfer_reserve_can_require_shaft_redesign():
    import json
    from pathlib import Path
    from scripts.check_transfer_holding import support_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = support_study(data,reserve=True)
    assert result == json.loads((data/"offset-grip-transfer-reserve.json").read_text())
    assert [r["combined_pass"] for r in result["rows"]] == [True,False,False,False]
    designs = [r["bending"]["nominal_support_stiffness_sizing"] for r in result["rows"]]
    assert designs[2]["equal"]["status"]=="feasible"
    assert all(d["status"]=="infeasible_with_rigid_adjustable_support" for d in designs[3].values())


def test_transfer_redesign_first_grid_passing_od_replays_governing_section():
    import json
    from pathlib import Path
    from scripts.check_transfer_holding import redesign_study
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties
    data=Path(__file__).resolve().parents[1]/"docs/physical_ai"
    out=redesign_study(data)
    assert out==json.loads((data/"offset-grip-transfer-redesign.json").read_text())
    prev,pick=out["scanned"][-2:]
    assert pick["nominal_od_um"]==18012 and prev["nominal_od_um"]==18011
    assert all(not row["structural_passes"] for row in out["scanned"][:-1])
    for row in (prev,pick):
        inputs=dict(out["baseline_inputs"])
        inputs["outer_diameter_m"]=(row["nominal_od_um"]-20)/1e6
        inputs["inner_diameter_m"]=inputs.pop("inner_diameter_limits_m")[1]
        del inputs["outer_diameter_limits_m"]
        replay=_shaft_mass_properties(inputs)["static_bending"]["support_stiffness_tolerance"]
        assert replay["passes"]==row["structural_passes"] and replay["deflection_margin_m"]==row["deflection_margin_m"]
    assert out["nominal_mass_increase_kg"]==pytest.approx(.000532866)


def test_transfer_redesign_timing_uses_fixed_command_and_governing_inertia():
    import json
    from pathlib import Path
    from scripts.check_transfer_holding import redesign_timing_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    out = redesign_timing_study(data)
    assert out == json.loads((data/"offset-grip-transfer-redesign-timing.json").read_text())
    assert out["command_n"] == 285
    for design in (out["baseline"],out["redesign"]):
        assert len(design["corners"]) == 4 and design["timing_passes"]
        worst = design["worst_ready_corner"]
        assert worst["id_m"] == .0116 and worst["od_m"] == (design["nominal_od_um"]+20)/1e6
        assert not worst["requested_acceleration_passes"]
        assert worst["bounded_ready_s"] == pytest.approx(worst["approach_s"]+285/990+.05+.002)
        assert worst["inertia_margin_kg_m2"] > 0
    assert not out["baseline"]["combined_pass"] and out["redesign"]["combined_pass"]
    assert out["redesign"]["worst_ready_corner"]["bounded_ready_margin_s"] == pytest.approx(6.36295117e-6)


def test_transfer_delay_budget_and_ramp_replay():
    import json
    from pathlib import Path
    from scripts.check_transfer_holding import delay_budget_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = delay_budget_study(data)
    assert result == json.loads((data/"offset-grip-transfer-delay.json").read_text())
    corner = result["governing_corner"]
    assert (corner["od_m"],corner["id_m"]) == (.018032,.0116)
    assert result["remaining_delay_s"] == pytest.approx(6.362951168e-6)
    assert [t["original_rate_passes"] for t in result["trials"]] == [True,False,False,False]
    for trial in result["trials"]:
        expected = 285 / (.99*(1.354-1.0141148491700442-.05-trial["controller_delay_s"]))
        assert trial["minimum_common_nominal_ramp_n_s"] == pytest.approx(expected,rel=1e-12)
        assert len(trial["corners"]) == 4 and all(c["replay_passes"] for c in trial["corners"])


def test_transfer_rate_grid_reserve_and_cap():
    import json
    from pathlib import Path
    from scripts.check_transfer_holding import rate_grid_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = rate_grid_study(data)
    assert result == json.loads((data/"offset-grip-transfer-rate-grid.json").read_text())
    assert result["selected_rate_n_s"] == 1004
    for name,index in (("minimum_passing",1004),("lower_neighbor",1003)):
        row = result[name]
        assert len(row["corners"]) == 4 and row["rate_n_s"] == index
        for point in row["corners"]:
            assert point["passes"] == (point["ready_s"] <= 1.3539)
    worst = min(result["minimum_passing"]["corners"],key=lambda c:c["deadline_margin_s"])
    assert worst["deadline_margin_s"] == pytest.approx(.000153290393)
    assert rate_grid_study(data,1003.99)["selected_rate_n_s"] is None
    assert rate_grid_study(data,1004)["selected_rate_n_s"] == 1004
    with pytest.raises(ValueError):
        rate_grid_study(data,float("nan"))


def test_transfer_ticks_replay_all_corners_and_previous_integer_rate():
    import json
    from fractions import Fraction
    from pathlib import Path
    from scripts.check_transfer_holding import study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = study(data,ticks=True)
    assert result == json.loads((data/"offset-grip-transfer-ticks.json").read_text())
    for case,expected in zip(result["cases"],(1004,1006,1007),strict=True):
        assert case["selected_rate_n_s"] == expected
        period = Fraction(case["tick_period_us"],10**6)
        for key,rate in (("minimum_passing",expected),("lower_neighbor",expected-1)):
            grid = case[key]
            assert grid["rate_n_s"] == rate and len(grid["corners"]) == 4
            for corner in grid["corners"]:
                tick = corner["tick_index"]
                assert (tick-1)*period < Fraction(corner["ready_s"]) <= tick*period
                assert corner["passes"] == (tick*period <= Fraction("1.3539"))
            assert grid["passes"] == (rate == expected)


def test_transfer_arbitrary_phase_bounds_and_actual_failing_ticks():
    import json
    import math
    from fractions import Fraction
    from pathlib import Path
    from scripts.check_transfer_holding import study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = study(data,phase=True)
    assert result == json.loads((data/"offset-grip-transfer-phase.json").read_text())
    cutoff = Fraction("1.3539")
    for case,synced,robust in zip(result["cases"],(1004,1006,1007),(1005,1006,1008),strict=True):
        assert case["synchronized_minimum_rate_n_s"] == synced and case["selected_rate_n_s"] == robust
        period = Fraction(case["tick_period_us"],10**6)
        for key in ("lower_neighbor","minimum_passing"):
            grid = case[key]
            assert grid["passes"] == (key == "minimum_passing") and len(grid["corners"]) == 4
            for corner in grid["corners"]:
                ready = Fraction(corner["ready_s"])
                assert corner["passes"] == (ready+period <= cutoff)
                if not corner["passes"]:
                    witness = corner["failing_phase"]
                    phase = Fraction(witness["first_tick_offset_s"])
                    index = math.ceil((ready-phase)/period)
                    assert 0 <= phase < period and index == witness["tick_index"]
                    assert phase+index*period > cutoff


def test_transfer_jitter_gaps_skipped_update_and_inverse_boundary():
    import json
    import math
    from fractions import Fraction
    from pathlib import Path
    from scripts.check_transfer_holding import jitter_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = jitter_study(data)
    assert result == json.loads((data/"offset-grip-transfer-jitter.json").read_text())
    for case,expected in zip(result["cases"],(1008,1008,1012),strict=True):
        assert case["selected_rate_n_s"] == expected
        gap = Fraction(case["maximum_update_gap_us"],10**6)
        for label in ("minimum_passing","lower_neighbor"):
            grid = case[label]
            latest = max(Fraction(row["ready_s"]) for row in grid["corners"])
            limit = grid["maximum_supported_gap_s"]
            assert latest+Fraction(limit) <= Fraction("1.3539") < latest+Fraction(math.nextafter(limit,math.inf))
            assert grid["passes"] == (latest+gap <= Fraction("1.3539")) == (label=="minimum_passing")
            for row in grid["corners"]:
                if not row["passes"]:
                    witness = row["failing_gap"]
                    assert witness["previous_update_s"] < row["ready_s"] <= witness["next_update_s"]
                    assert witness["next_update_s"] > 1.3539
                    assert witness["next_update_s"]-witness["previous_update_s"] == pytest.approx(float(gap))


def test_period_budget_limit_next_period_and_insufficient_rate():
    import json
    from fractions import Fraction
    from pathlib import Path
    from scripts.check_transfer_holding import period_budget_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    out = period_budget_study(data)
    assert out == json.loads((data/"offset-grip-transfer-period.json").read_text())
    for case,period in zip(out["cases"],(1191,1091,545),strict=True):
        assert case["maximum_period_us"] == period
        for replay in (case["selected"],case["next_period"]):
            assert len(replay["corners"]) == 4
            gap = Fraction(replay["period_us"]*(1+case["max_consecutive_misses"])+2*case["timestamp_jitter_us"],10**6)
            for row in replay["corners"]:
                assert row["passes"] == (Fraction(row["ready_s"])+gap<=Fraction("1.3539"))
            assert replay["passes"] == (replay["period_us"] == period)
    small = period_budget_study(data,1004.9)
    assert small["modeled_rate_n_s"] == 1004
    assert [r["maximum_period_us"] for r in small["cases"]] == [53,None,None]
    assert all(r["maximum_period_us"] is None for r in period_budget_study(data,0)["cases"])


def test_transfer_command_window_mechanical_and_sampling_intersection():
    import json
    from fractions import Fraction
    from pathlib import Path
    from scripts.check_transfer_holding import command_window_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = command_window_study(data)
    assert result == json.loads((data/"offset-grip-transfer-command-window.json").read_text())
    lo = result["lower_mechanical_witness"]["bound_n"]+result["tracking_tolerance_n"]
    hi = result["upper_mechanical_witness"]["bound_n"]-result["tracking_tolerance_n"]
    assert 270 < lo <= 285 < 300 <= hi < 315
    assert [c["feasible_commands_n"] for c in result["cases"]] == [[285],[],[285],[285,300]]
    for case in result["cases"]:
        gap = Fraction((1+case["maximum_skips"])*case["period_us"]+2*case["jitter_us"],10**6)
        for row in case["commands_checked"]:
            assert len(row["corners"]) == 4
            for corner in row["corners"]:
                assert corner["passes"] == (Fraction(corner["ready_s"])+gap <= Fraction("1.3539"))


def test_transfer_command_structure_tracks_closing_torque_and_fixed_bending():
    import json
    import math
    from pathlib import Path
    from scripts.check_transfer_holding import command_structure_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    out = command_structure_study(data)
    assert out == json.loads((data/"offset-grip-transfer-command-structure.json").read_text())
    assert out["archived_reference_torque_nm"] == .4
    diameter,bore = .017992,.0118
    polar = math.pi*(diameter**4-bore**4)/32
    stress = (100*.2/4)*(diameter/2)/(polar/2)
    margins = []
    for cmd in out["commands"]:
        for endpoint in cmd["tracking_endpoints"]:
            torque = 2*endpoint["actual_preload_n"]*.002/(2*math.pi*.5)
            assert endpoint["shaft_torque_nm"] == pytest.approx(torque)
            assert endpoint["motor_torque_nm"] == pytest.approx(torque/4)
            peak = max(endpoint["corners"],key=lambda c:c["combined_stress_pa"])
            assert peak["twist_rad"] == pytest.approx(.2*torque/(80e9*polar))
            shear = torque*(diameter/2)/polar
            assert peak["combined_stress_pa"] == pytest.approx(math.hypot(stress,math.sqrt(3)*shear))
            margins.append(peak["deflection_margin_m"])
    assert max(margins) == min(margins) and min(margins)>0
    assert [c["combined_commands_n"] for c in out["cases"]] == [[285],[],[285],[285,300]]


def test_transverse_capacity_bracket_and_governing_stiffness():
    import json
    from pathlib import Path
    from scripts.check_transfer_holding import transverse_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    out = transverse_study(data)
    assert out == json.loads((data/"offset-grip-transfer-transverse.json").read_text())
    # Effective deflection budget divided by independently archived per-newton compliance.
    source = json.loads((data/"offset-grip-transfer-command-structure.json").read_text())
    for command,reference in zip(out["commands"],source["commands"],strict=True):
        margin = min(c["deflection_margin_m"] for c in reference["tracking_endpoints"][0]["corners"])
        capacity = 100*(20e-6-60e-9)/(20e-6-60e-9-margin)
        ok,fail = command["maximum_passing"],command["first_failing"]
        assert ok["load_n"] <= capacity < fail["load_n"]
        assert fail["load_n"]-ok["load_n"] == pytest.approx(out["load_grid_step_n"])
        assert ok["passes"] and not fail["passes"] and len(ok["corners_by_preload"]) == 8
        witnesses = [c for c in fail["corners_by_preload"] if not c["passes"]]
        assert len(witnesses) == 2 and all(c["corner"]=="outer_minimum__inner_maximum" for c in witnesses)
        assert all(c["failed_criteria"]==["minimum_support_stiffness_span_displacement"] for c in witnesses)


def test_transfer_overload_resizes_section_and_replays_its_inertia():
    import json
    import math
    from pathlib import Path
    from scripts.check_transfer_holding import overload_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    out = overload_study(data)
    assert out == json.loads((data/"offset-grip-transfer-overload.json").read_text())
    small,selected = out["lower_neighbor"],out["selected"]
    assert (small["nominal_od_um"],selected["nominal_od_um"]) == (18192,18193)
    assert all(not row["passes"] for row in small["load_cases"])
    assert all(row["passes"] for row in selected["load_cases"])
    delta = math.pi/4*(.018193**2-.018012**2)*.2*7850
    assert out["nominal_mass_penalty_kg"] == pytest.approx(delta)
    assert [c["feasible_commands_n"] for c in out["timing"]] == [[],[],[285],[285,300]]
    for c in out["timing"]:
        for cmd in c["commands_checked"]:
            assert len(cmd["corners"]) == 4
            assert cmd["worst_corner"]["od_m"] == .018213 and cmd["worst_corner"]["id_m"] == .0116
    old = json.loads((data/"offset-grip-transfer-command-window.json").read_text())
    assert old["cases"][0]["feasible_commands_n"] == [285]


def test_lightweight_transfer_frontier_has_analytic_mass_and_worst_inertia():
    import json
    import math
    from pathlib import Path
    from scripts.check_transfer_holding import lightweight_study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    report = lightweight_study(data)
    assert report == json.loads((data/"offset-grip-transfer-lightweight.json").read_text())
    assert report["minimum_mass_bore_um"] == 15700 and report["minimum_inertia_bore_um"] == 11700
    rows = report["rows"]
    for r in rows:
        d,b = r["minimum_structural_od_um"]/1e6,r["bore_um"]/1e6
        assert r["nominal_mass_kg"] == pytest.approx(7850*.2*math.pi*(d*d-b*b)/4)
        assert r["worst_shaft_inertia_kg_m2"] == pytest.approx(7850*.2*math.pi*((d+.00002)**4-(b-.0001)**4)/32)
        assert r["previous_od_fails"] and r["feasible_commands_n"] == [285,300]
    assert all(a["nominal_mass_kg"]>b["nominal_mass_kg"] and a["worst_shaft_inertia_kg_m2"]<b["worst_shaft_inertia_kg_m2"]
               for a,b in zip(rows,rows[1:]))
    assert report["pareto_bores_um"] == [r["bore_um"] for r in rows]


def test_transfer_installation_envelope_radial_margins_and_exact_boundary(monkeypatch):
    import json
    from pathlib import Path
    from scripts import check_transfer_holding as script

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    report = script.envelope_fit_study(data)
    assert report == json.loads((data/"offset-grip-transfer-envelope-fit.json").read_text())
    pick = report["selected"]
    assert pick["bore_um"] == 14700 and pick["radial_margin_um"] == {"housing":49,"passage":300}
    qualified = script.lightweight_study(data)
    monkeypatch.setattr(script,"lightweight_study",lambda data:qualified)
    exact = script.envelope_fit_study(data,19502,14400)["selected"]
    assert exact["bore_um"] == 14700 and exact["limiting_clearances"] == ["housing","passage"]
    assert exact["radial_margin_um"] == {"housing":0,"passage":0}
    assert script.envelope_fit_study(data,19501,14400)["selected"] is None
    assert script.envelope_fit_study(data,19502,14401)["selected"] is None
    with pytest.raises(ValueError):
        script.envelope_fit_study(data,housing_radial_clearance_um=-1)


def test_transfer_offset_fit_witnesses_and_center_offset_boundaries(monkeypatch):
    import json
    from pathlib import Path
    from scripts import check_transfer_holding as script

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    reference = script.envelope_fit_study(data)
    monkeypatch.setattr(script,"envelope_fit_study",lambda data,**kwargs:reference)
    result = script.offset_fit_study(data)
    assert result == json.loads((data/"offset-grip-transfer-offset-fit.json").read_text())
    for candidate in result["candidates"]:
        for side,w in candidate["interfaces"].items():
            gap = (19600-w["actual_od_um"])/2 if side=="housing" else (w["actual_bore_um"]-13800)/2
            assert w["remaining_radial_margin_um"] == pytest.approx(gap-100-result["center_offsets_um"][side]-w["displacement_bound_um"])
    pick = result["selected"]
    assert pick["bore_um"] == 14200 and pick["limiting_interfaces"] == ["passage"]
    assert pick["interfaces"]["passage"]["permitted_center_offset_um"] == pytest.approx(30.5552978)
    assert script.offset_fit_study(data,29,20)["selected"]["bore_um"] == 14700
    assert script.offset_fit_study(data,30,30)["selected"]["bore_um"] == 14200
    assert script.offset_fit_study(data,30,31)["selected"] is None
    with pytest.raises(ValueError):
        script.offset_fit_study(data,-1,0)


def test_transfer_angle_fit_tilted_insert_bounds_and_zero_angle(monkeypatch):
    import json
    import math
    from pathlib import Path
    from scripts import check_transfer_holding as script

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    offsets = script.offset_fit_study(data)
    monkeypatch.setattr(script,"offset_fit_study",lambda data,**kw:offsets)
    out = script.angle_fit_study(data)
    assert out == json.loads((data/"offset-grip-transfer-angle-fit.json").read_text())
    pick = out["selected"]
    assert pick["bore_um"] == 14200
    passage = pick["interfaces"]["passage"]
    a = .05/1000
    assert passage["angular_loss_um"] == pytest.approx(2e5*math.tan(a)+6900*(1/math.cos(a)-1))
    assert passage["final_margin_um"] == pytest.approx(.5552891674)
    max_a = passage["maximum_supported_angle_mrad"]
    assert script.angle_fit_study(data,.1,max_a)["selected"]["bore_um"]==14200
    assert script.angle_fit_study(data,.1,max_a+1e-9)["selected"] is None
    zero = script.angle_fit_study(data,0,0)["selected"]
    assert zero["interfaces"]["housing"]["final_margin_um"] == offsets["selected"]["interfaces"]["housing"]["remaining_radial_margin_um"]
    with pytest.raises(ValueError):
        script.angle_fit_study(data,float("nan"),0)


def test_transfer_span_fit_independent_shape_and_recovered_selection():
    import json
    import math
    from pathlib import Path
    from scripts.check_transfer_holding import study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    report = study(data,span_fit=True)
    assert report == json.loads((data/"offset-grip-transfer-span-fit.json").read_text())
    pick = report["selected"]
    assert pick["bore_um"]==14200 and pick["separate_extrema_margin_um"]<0
    for side,w in pick["interfaces"].items():
        od,bore = w["actual_od_um"]/1e6,w["actual_bore_um"]/1e6
        theta = report["angles_mrad"][side]/1000
        second = math.pi*(od**4-bore**4)/64
        midpoint = 105*.2**3/(48*200e9*second)
        def displacement(x):
            u = min(x,1-x)
            return 1e6*((1-x)*52.5/1e9+x*52.5/798e6+midpoint*(3*u-4*u**3)+x*.2*math.tan(theta))
        peak = w["combined_displacement_um"]
        assert max(displacement(i/2000) for i in range(2001)) <= peak+1e-12
        assert displacement(w["peak_position_from_left_m"]/.2) == pytest.approx(peak,abs=1e-10)
    assert pick["interfaces"]["passage"]["remaining_radial_margin_um"] == pytest.approx(5.00526031)


def test_span_fit_inverse_angles_replay_selected_stock_at_boundary(monkeypatch):
    import json
    import math
    from pathlib import Path
    from scripts import check_transfer_holding as script

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    archive = json.loads((data/"offset-grip-transfer-span-fit.json").read_text())
    pick = archive["selected"]
    reference = script.envelope_fit_study(data)
    reference["qualified_stock"] = [r for r in reference["qualified_stock"] if r["bore_um"]==pick["bore_um"]]
    monkeypatch.setattr(script,"envelope_fit_study",lambda *args,**kwargs:reference)
    for side in ("housing","passage"):
        cap = pick["interfaces"][side]["angle_capacity"]
        assert len(cap["corner_limits"])==4 and cap["maximum_mrad"]>cap["separate_maximum_mrad"]
        assert cap["boundary_margin_um"]>=0>cap["next_margin_um"]
        for angle,verdict in ((cap["maximum_mrad"],True),(math.nextafter(cap["maximum_mrad"],math.inf),False)):
            angles = dict(archive["angles_mrad"])
            angles[side] = angle
            out = script.offset_fit_study(data,span_angles=angles)
            assert out["candidates"][0]["interfaces"][side]["passes"] is verdict


def test_transfer_runout_separate_amplitudes_and_angle_replay(monkeypatch):
    import json
    import math
    from pathlib import Path
    from scripts import check_transfer_holding as script

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    out = script.study(data,runout=True)
    assert out == json.loads((data/"offset-grip-transfer-runout.json").read_text())
    baseline = json.loads((data/"offset-grip-transfer-span-fit.json").read_text())
    pick = out["selected"]
    reference = script.envelope_fit_study(data)
    reference["qualified_stock"] = [r for r in reference["qualified_stock"] if r["bore_um"]==pick["bore_um"]]
    monkeypatch.setattr(script,"envelope_fit_study",lambda *args,**kwargs:reference)
    for side,amplitude in (("housing",10),("passage",4)):
        free = baseline["selected"]["interfaces"][side]
        loaded = pick["interfaces"][side]
        assert free["remaining_radial_margin_um"]-loaded["remaining_radial_margin_um"] == pytest.approx(amplitude)
        maximum = loaded["angle_capacity"]["maximum_mrad"]
        assert maximum < free["angle_capacity"]["maximum_mrad"]
        for angle,status in ((maximum,True),(math.nextafter(maximum,math.inf),False)):
            options = {("housing_angle_mrad" if side=="housing" else "passage_angle_mrad"):angle}
            assert (script.study(data,runout=True,**options)["selected"] is not None) is status
    assert script.study(data,span_fit=True,bore_runout_um=5.01)["selected"] is None
    with pytest.raises(ValueError):
        script.study(data,runout=True,od_runout_um=-1)


def test_inverse_installation_budget_scaling_and_radial_limits(monkeypatch):
    import json
    import math
    from fractions import Fraction
    from pathlib import Path
    from scripts import check_transfer_holding as script

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    out = json.loads((data/"offset-grip-transfer-runout.json").read_text())
    pick = out["selected"]
    reference = script.envelope_fit_study(data)
    reference["qualified_stock"] = [r for r in reference["qualified_stock"] if r["bore_um"]==pick["bore_um"]]
    monkeypatch.setattr(script,"envelope_fit_study",lambda *args,**kwargs:reference)
    cap = pick["installation_capacity"]
    for side,option in (("housing","od_runout_um"),("passage","bore_runout_um")):
        bound = cap["radial_amplitude_um"][side]["maximum"]
        for val,expected in ((bound,True),(math.nextafter(bound,math.inf),False)):
            trial = script.study(data,runout=True,**{option:val})
            assert trial["candidates"][0]["interfaces"][side]["passes"] == expected
    s = cap["common_offset_and_amplitude_scale"]
    assert s["maximum"] == pytest.approx(1.041885846) and s["boundary_margin_um"]>=0>s["next_margin_um"]
    assert s["next_value"] == math.nextafter(s["maximum"],math.inf)
    assert s["governing"] == ["passage/outer_minimum__inner_minimum"]
    constraints = [("left",Fraction(8),Fraction(0)),("right",Fraction(7),Fraction(3))]
    control = script._installation_capacity(constraints)
    assert 3*Fraction(control["maximum"])<=7<3*Fraction(control["next_value"])
    assert script._installation_capacity(constraints[:1])["status"]=="unbounded"
    assert script._installation_capacity([("left",Fraction(-1),Fraction(0))])["status"]=="infeasible_at_zero"


def test_transfer_robust_fit_refined_choices_and_forward_scaled_replay():
    import json
    from pathlib import Path
    from scripts import check_transfer_holding as script

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = script.robust_fit_study(data)
    assert result == json.loads((data/"offset-grip-transfer-robust-fit.json").read_text())
    assert len(result["candidates"]) == 11
    for scenario,bore in zip(result["scenarios"],(14550,14500,14500),strict=True):
        pick = scenario["selected"]
        assert pick["bore_um"] == bore and pick["timing_commands_n"] == [285,300]
        lighter = next(c for c in result["candidates"] if c["bore_um"]==bore+50)
        sections = script.lightweight_study(data,nominal_bores_um=[bore,lighter["bore_um"]])
        scale = scenario["required_scale"]
        forward = script.offset_fit_study(data,stock_study=sections,housing_offset_um=round(40*scale),
                                          passage_offset_um=round(20*scale),span_angles={"housing":.1,"passage":.053},
                                          runout_um={"housing":10*scale,"passage":4*scale})
        assert [r["fits"] for r in forward["candidates"]] == [True,False]
        assert all(r["previous_od_fails"] for r in sections["rows"])
