import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from scripts import draw_transfer_shaft as drawing


def test_drawing_matches_qualified_stock_and_archived_svg():
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    output = drawing.render_shaft(data)
    assert output == (data/"transfer-shaft.svg").read_text()
    root = ET.fromstring(output)
    report = json.loads((data/"offset-grip-transfer-robust-fit.json").read_text())
    pick = next(s["selected"] for s in report["scenarios"] if s["required_scale"]==1.25)
    od,bore = pick["nominal_od_um"]/1000,pick["bore_um"]/1000
    labels = " ".join(root.itertext())
    assert f"Ø{od:.3f} ± 0.020" in labels and f"Ø{bore:.3f} ± 0.100" in labels
    mass_g = math.pi*(od**2-bore**2)/4*200*7850/1e6
    assert f"{mass_g:.3f} g" in labels and "200 nominal" in labels
    assert float(root.find(".//*[@id='bore']").get("r"))/97 == pytest.approx(bore/od)
    assert float(root.find(".//*[@id='side-outline']").get("height"))/600 == pytest.approx(od/200)


def test_missing_qualified_stock_cannot_produce_drawing(monkeypatch):
    monkeypatch.setattr(drawing,"robust_fit_study",lambda _:{"scenarios":[{"required_scale":1.25,"selected":None}]})
    with pytest.raises(ValueError,match="No shaft qualifies"):
        drawing.render_shaft(None)


def test_step_readback_matches_mass_dimensions_and_public_metadata(tmp_path):
    pytest.importorskip("build123d")
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    blank = drawing.selected_shaft(data)
    shipped = data/"transfer-shaft.step"
    volume = drawing.audit_step(shipped,blank)
    assert volume*blank.density_kg_m3/1e6 == pytest.approx(blank.mass_g,rel=1e-9)
    generated = tmp_path/"replayed.step"
    assert drawing.export_shaft_step(data,generated) == pytest.approx(volume,rel=1e-12)
    header = generated.read_text().split("ENDSEC;",1)[0]
    assert "Transfer shaft blank" in header and "Author" in header
    assert str(Path.home()) not in generated.read_text() and str(tmp_path) not in generated.read_text()


def test_step_audit_rejects_incorrect_bore_and_closed_end(tmp_path):
    from dataclasses import replace
    cad = pytest.importorskip("build123d")
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    blank = drawing.selected_shaft(data)
    with pytest.raises(ValueError,match="dimensions"):
        drawing.audit_step(data/"transfer-shaft.step",replace(blank,bore_mm=blank.bore_mm+.1))
    closed = tmp_path/"closed.step"
    assert cad.export_step(cad.extrude(cad.Plane.YZ*cad.Circle(blank.od_mm/2),amount=blank.length_mm),closed)
    with pytest.raises(ValueError,match="annular"):
        drawing.audit_step(closed,blank)


def test_urdf_hollow_shaft_inertial_frame_and_si_tensor():
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    text = drawing.render_urdf(data)
    assert text == (data/"transfer-shaft.urdf").read_text()
    robot = ET.fromstring(text)
    link, = robot.findall("link")
    assert robot.tag == "robot" and robot.find("joint") is None
    assert link.find("visual") is None and link.find("collision") is None
    origin = link.find("inertial/origin")
    assert [float(n) for n in origin.get("xyz").split()] == [.1,0,0]
    assert origin.get("rpy") == "0 0 0"
    # Independent subtraction of two solid cylinders, lengths and radii in metres.
    def cylinder(radius):
        mass = 7850*math.pi*radius**2*.2
        return mass,mass*radius**2/2,mass*(.2**2/12+radius**2/4)
    outer,void = cylinder(.019192/2),cylinder(.014500/2)
    mass,axial,transverse = (a-b for a,b in zip(outer,void,strict=True))
    assert float(link.find("inertial/mass").get("value")) == pytest.approx(mass,rel=1e-12)
    inertia = {k:float(v) for k,v in link.find("inertial/inertia").attrib.items()}
    assert inertia == pytest.approx(dict(ixx=axial,iyy=transverse,izz=transverse,ixy=0,ixz=0,iyz=0),rel=1e-12)


def test_visual_urdf_resolves_watertight_tube_in_metres(tmp_path):
    import numpy as np
    import trimesh

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    urdf = tmp_path/"transfer-shaft-visual.urdf"
    drawing.export_visual_urdf(data,urdf)
    assert urdf.read_bytes() == (data/urdf.name).read_bytes()
    link = ET.parse(urdf).getroot().find("link")
    original = ET.parse(data/"transfer-shaft.urdf").getroot().find("link")
    assert link.find("inertial/inertia").attrib == original.find("inertial/inertia").attrib
    assert link.find("collision") is None
    reference = link.find("visual/geometry/mesh")
    assert reference.attrib == {"filename":"transfer-shaft-visual.obj"}
    obj = urdf.parent/reference.get("filename")
    assert obj.read_bytes() == (data/obj.name).read_bytes()
    mesh = trimesh.load_mesh(obj)
    assert mesh.is_watertight and mesh.is_winding_consistent and mesh.is_volume
    assert mesh.body_count == 1 and mesh.euler_number == 0
    assert mesh.bounds == pytest.approx(np.array([[0,-.009596,-.009596],[.2,.009596,.009596]]))
    # Intersect every longitudinal triangle edge with the transverse midplane.
    section = []
    for triangle in mesh.triangles:
        for a,b in zip(triangle,np.roll(triangle,-1,axis=0),strict=True):
            if min(a[0],b[0])<.1<max(a[0],b[0]):
                section.append(np.linalg.norm((a[1:]+b[1:])/2))
    radial = np.array(section)
    for group,radius in ((radial[radial<.008],.00725),(radial[radial>=.008],.009596)):
        assert group.max() == pytest.approx(radius,abs=1e-12)
        assert group.min() >= radius-10e-6
    # A cap spanning the axis would intersect a straight axial ray.
    for triangle in mesh.triangles:
        yz = triangle[:,1:]
        cross = yz[:,0]*np.roll(yz[:,1],-1)-yz[:,1]*np.roll(yz[:,0],-1)
        assert not (np.all(cross>0) or np.all(cross<0))


def test_annular_collision_boxes_cover_wedges_preserve_lumen(tmp_path):
    import numpy as np

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    target = tmp_path/"transfer-shaft-collision.urdf"
    drawing.export_collision_urdf(data,target)
    assert target.read_bytes() == (data/target.name).read_bytes()
    link = ET.parse(target).getroot().find("link")
    assert (tmp_path/link.find("visual/geometry/mesh").get("filename")).read_bytes() == (data/"transfer-shaft-visual.obj").read_bytes()
    assert link.find("inertial/inertia").attrib == ET.parse(data/"transfer-shaft.urdf").getroot().find("link/inertial/inertia").attrib
    boxes = link.findall("collision")
    assert len(boxes) == 72
    outer,inner = .009596,.00725
    half = math.pi/len(boxes)
    # Include each shared boundary and each sector center. Check five radii in every sector.
    for i,box in enumerate(boxes):
        cx,cy,cz = map(float,box.find("origin").get("xyz").split())
        angle,pitch,yaw = map(float,box.find("origin").get("rpy").split())
        length,height,width = map(float,box.find("geometry/box").get("size").split())
        assert cx-length/2==0 and cx+length/2==.2 and pitch==yaw==0
        assert abs(angle-i*2*half)<1e-14
        for phi in np.linspace(angle-half,angle+half,11):
            for radius in np.linspace(inner,outer,5):
                dy,dz = radius*math.cos(phi)-cy,radius*math.sin(phi)-cz
                assert abs(dy*math.cos(angle)+dz*math.sin(angle)) <= height/2
                assert abs(-dy*math.sin(angle)+dz*math.cos(angle)) <= width/2
        center = math.hypot(cy,cz)
        assert 2*(inner-(center-height/2)) < 13.802e-6
        assert 2*(math.hypot(center+height/2,width/2)-outer) < 18.251e-6


def test_requested_collision_accuracy_and_minimum_count(tmp_path):
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    blank = drawing.selected_shaft(data)
    target = tmp_path/"fine.urdf"
    drawing.export_collision_urdf(data,target,max_error_um=5)
    boxes = ET.parse(target).findall("link/collision")
    assert len(boxes) == 140
    for box in boxes:
        _,cy,cz = map(float,box.find("origin").get("xyz").split())
        _,height,width = map(float,box.find("geometry/box").get("size").split())
        center = math.hypot(cy,cz)
        assert 2e6*(math.hypot(center+height/2,width/2)-blank.od_mm/2000) < 5
        assert 2e6*(blank.bore_mm/2000-center+height/2) < 5
    assert 2e6*(blank.od_mm/2000)*(math.sqrt(1+math.sin(math.pi/136)**2)-1)>5
    assert drawing.collision_sector_count(blank,100000)==4
    for invalid in (0,-1,float("nan"),float("inf"),1e-12,True):
        with pytest.raises(ValueError):
            drawing.collision_sector_count(blank,invalid)


def test_manufacturing_collision_envelope_has_nominal_visual_and_inertia(tmp_path):
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    target = tmp_path/"material.urdf"
    # At 4.833 µm the nominal OD admits 140 boxes but the manufactured OD needs 144.
    drawing.export_collision_urdf(data,target,max_error_um=4.833,manufacturing_envelope=True)
    link = ET.parse(target).getroot().find("link")
    nominal = ET.parse(data/"transfer-shaft-collision.urdf").getroot().find("link")
    assert ET.tostring(link.find("inertial")) == ET.tostring(nominal.find("inertial"))
    assert (tmp_path/link.find("visual/geometry/mesh").get("filename")).read_bytes() == (data/"transfer-shaft-visual.obj").read_bytes()
    boxes = link.findall("collision")
    assert len(boxes) == 144
    outer,bore = .019212/2,.0144/2
    h = math.pi/len(boxes)
    for box in boxes:
        _,cy,cz = map(float,box.find("origin").get("xyz").split())
        _,dy,dz = map(float,box.find("geometry/box").get("size").split())
        center = math.hypot(cy,cz)
        assert center-dy/2 <= bore*math.cos(h)
        assert center+dy/2 >= outer and dz/2 >= outer*math.sin(h)
        assert (math.hypot(center+dy/2,dz/2)-outer)*2e6 <= 4.833
        assert (bore-(center-dy/2))*2e6 <= 4.833


def test_transverse_uncertainty_encloses_translated_wall_and_keeps_bore(tmp_path,monkeypatch):
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    blank = drawing.selected_shaft(data)
    monkeypatch.setattr(drawing,"selected_shaft",lambda _:blank)
    target = tmp_path/"translated.urdf"
    drawing.export_collision_urdf(data,target,manufacturing_envelope=True,center_offset_um=50,max_error_um=5)
    link = ET.parse(target).getroot().find("link")
    boxes = link.findall("collision")
    assert len(boxes)==140
    R,r = .019212/2+50e-6,.014400/2-50e-6
    for box in boxes:
        _,cy,cz = map(float,box.find("origin").get("xyz").split())
        length,dy,dz = map(float,box.find("geometry/box").get("size").split())
        center = math.hypot(cy,cz)
        assert length==.2
        assert center+dy/2 >= R and dz/2 >= R*math.sin(math.pi/140)
        assert center-dy/2 <= r*math.cos(math.pi/140)
        assert 2e6*(r-center+dy/2) < 5
        assert 2e6*(math.hypot(center+dy/2,dz/2)-R) < 5
    assert link.find("inertial/mass").get("value") == ET.parse(data/"transfer-shaft.urdf").find("link/inertial/mass").get("value")
    for invalid in (-1,float("inf"),float("nan"),True,7200,7201):
        with pytest.raises(ValueError):
            drawing.export_collision_urdf(data,tmp_path/"invalid.urdf",manufacturing_envelope=True,center_offset_um=invalid)
    assert not (tmp_path/"invalid.urdf").exists()


def test_midpoint_tilt_collision_contains_rotated_end_rings(tmp_path,monkeypatch):
    import numpy as np

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    blank = drawing.selected_shaft(data)
    monkeypatch.setattr(drawing,"selected_shaft",lambda _:blank)
    target = tmp_path/"tilt.urdf"
    drawing.export_collision_urdf(data,target,max_error_um=5,manufacturing_envelope=True,center_offset_um=50,tilt_deg=.05)
    boxes = ET.parse(target).findall("link/collision")
    widths = np.array([list(map(float,b.find("geometry/box").get("size").split())) for b in boxes])
    centers = np.array([list(map(float,b.find("origin").get("xyz").split())) for b in boxes])
    angle = np.array([float(b.find("origin").get("rpy").split()[0]) for b in boxes])
    assert widths[0,0] == pytest.approx(.200016765631)
    extended = False
    for alpha in (0,math.radians(.025),math.radians(-.05),math.radians(.05)):
        for x in (-.1,0,.1):
            for radius in (.0144/2,.019212/2):
                for phi in np.linspace(0,2*math.pi,73):
                    y,z = radius*math.cos(phi),radius*math.sin(phi)
                    xx = .1+x*math.cos(alpha)-y*math.sin(alpha)
                    yy = x*math.sin(alpha)+y*math.cos(alpha)+30e-6
                    zz = z-40e-6
                    extended |= xx<0 or xx>.2
                    dx,dy,dz = (np.array([xx,yy,zz])-centers).T
                    assert np.any((abs(dx)<=widths[:,0]/2)&
                                  (abs(dy*np.cos(angle)+dz*np.sin(angle))<=widths[:,1]/2)&
                                  (abs(-dy*np.sin(angle)+dz*np.cos(angle))<=widths[:,2]/2))
    assert extended
    for invalid in (-1,90,float("nan"),float("inf"),5):
        with pytest.raises(ValueError):
            drawing.export_collision_urdf(data,target,tilt_deg=invalid)


def test_static_bow_collision_bounds_live_supported_annulus(tmp_path):
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    blank = drawing.selected_shaft(data)
    bounds = drawing.static_bow_bounds(data,blank)
    assert bounds["load_n"]==105
    assert bounds["center_displacement_m"] == pytest.approx(19.93858723e-6)
    span = .2
    I = math.pi*((.019192-.000020)**4-(.014500+.000100)**4)/64
    beam = 105*span**3/(48*200e9*I)
    for kr in (840e6,798e6):
        for i in range(1001):
            x = i/1000
            u = min(x,1-x)
            chord = ((1-x)/1e9+x/kr)*52.5
            actual = chord+beam*(3*u-4*u**3)
            slope = (52.5/kr-52.5/1e9+(1 if x<=.5 else -1)*beam*(3-12*u**2))/span
            assert actual <= bounds["center_displacement_m"]+1e-17
            assert abs(slope) <= bounds["slope_bound"]+1e-17
    target = tmp_path/"loaded.urdf"
    drawing.export_collision_urdf(data,target,static_bow=True,manufacturing_envelope=True,center_offset_um=50,tilt_deg=.05,max_error_um=5)
    root = ET.parse(target)
    box = root.find("link/collision")
    length,dy,dz = map(float,box.find("geometry/box").get("size").split())
    assert length == pytest.approx(.2000167656306667+2*(bounds["section_point_motion_m"]+
                        bounds["center_displacement_m"]*math.sin(math.radians(.05))),rel=1e-12)
    _,cy,cz = map(float,box.find("origin").get("xyz").split())
    assert 2*(math.hypot(cy,cz)+dy/2)*1000 == pytest.approx(19.48653290304703+2e3*(
        bounds["section_point_motion_m"]+bounds["center_displacement_m"]),abs=1e-8)


def test_loaded_collision_housing_and_pin_fit(tmp_path):
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    path = tmp_path/"fit.urdf"
    drawing.export_collision_urdf(data,path,manufacturing_envelope=True,center_offset_um=50,
                                  tilt_deg=.05,max_error_um=5,static_bow=True)
    report = drawing.check_collision_fit(path,19.7,13.9,.08)
    assert report["passes"] and report["limiting_interfaces"] == ["housing"]
    assert report["remaining_radial_margin_mm"] == pytest.approx({"housing":.00147175688,"pin":.00815474401})
    assert not drawing.check_collision_fit(path,19.69,13.9,.08)["passes"]
    fail = drawing.check_collision_fit(path,19.7,13.93,.08)
    assert not fail["passes"] and fail["limiting_interfaces"]==["pin"]
    with pytest.raises(ValueError):
        drawing.check_collision_fit(data/"transfer-shaft-visual.urdf",20,14,.1)
    for diameters in ((0,14,.1),(20,float("nan"),.1),(20,14,-.1)):
        with pytest.raises(ValueError):
            drawing.check_collision_fit(path,*diameters)


def test_collision_fit_uses_off_center_box_geometry(tmp_path):
    # 2x4 mm transverse rectangle centered at Y=4 mm, Z=5 mm.
    path = tmp_path/"box.urdf"
    path.write_text('<robot name="r"><link name="s"><collision><origin xyz="0 .004 .005" rpy="0 0 0"/>'
                    '<geometry><box size=".2 .002 .004"/></geometry></collision></link></robot>')
    fit = drawing.check_collision_fit(path,30,1)
    assert fit["open_diameter_mm"] == pytest.approx(2*math.hypot(3,3))
    assert fit["circumscribed_diameter_mm"] == pytest.approx(2*math.hypot(5,7))
    path.write_text(path.read_text().replace('rpy="0 0 0"','rpy="0 .1 0"'))
    with pytest.raises(ValueError):
        drawing.check_collision_fit(path,30,1)


def test_axial_pocket_reposition_touch_and_infeasible_cases():
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    path = data/"transfer-shaft-collision.urdf"
    def check(pocket,clearance=.1,housing=21.):
        return drawing.check_collision_fit(path,housing,13.,.05,pocket_x_mm=pocket,end_clearance_mm=clearance)
    fit = check((-.1,200.1))
    axial = fit["axial_pocket"]
    assert fit["passes"] and axial["translation_interval_mm"]==[0,0]
    shift = check((.9,201.1))
    assert shift["axial_pocket"]["translation_interval_mm"] == [1,1]
    assert shift["combined_fit_after_axial_translation"] and not shift["passes"]
    assert not check((.9,201.09))["axial_pocket"]["feasible"]
    assert not check((.9,201.1),housing=18)["combined_fit_after_axial_translation"]
    for pocket,clearance in (((2,1),0),((0,float("nan")),0),((0,201),-.1),(None,.1)):
        with pytest.raises(ValueError):
            check(pocket,clearance)


def test_axial_grid_tracking_selection_and_distinct_infeasibility():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    def check(left,right,step=.01,error=.005):
        return drawing.check_collision_fit(path,21,13,pocket_x_mm=[left,right],end_clearance_mm=.08,
                                          axial_step_mm=step,axial_uncertainty_mm=error)["axial_pocket"]["positioning"]
    report = check(-.1,200.12)
    assert report["first_grid_index"]==-1 and report["last_grid_index"]==3
    assert report["recommended_command_mm"]==.01 and report["worst_end_margin_mm"]==.025
    assert check(-.081,200.081)["status"]=="uncertainty_exceeds_pocket"
    assert check(-.077,200.084,error=0)["status"]=="no_grid_position"
    assert check(-.07,200.07)["status"]=="pocket_too_short"
    tie = check(-.11,200.10,step=.01,error=0)
    assert tie["recommended_command_mm"]==-.01
    with pytest.raises(ValueError):
        check(-.1,200.12,step=0)
    with pytest.raises(ValueError):
        check(-.1,200.12,error=float("nan"))


def test_axial_stroke_grid_and_end_witnesses():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    def replay(stroke,step=.01):
        return drawing.check_collision_fit(path,21,13,pocket_x_mm=(-.1,200.12),end_clearance_mm=.08,
            axial_step_mm=step,axial_uncertainty_mm=.005,axial_stroke_mm=stroke)["axial_pocket"]["positioning"]
    moving = replay((-.005,.020))
    assert moving["recommended_command_mm"] == 0.
    assert moving["actual_translation_range_mm"] == [-.010,.025]
    assert moving["limiting_endpoints"] == ["minimum_stroke_left"]
    assert moving["worst_end_margin_mm"] == pytest.approx(.010)
    assert replay((0,.06))["status"]=="stroke_exceeds_available_travel"
    assert replay((.001,.051))["status"]=="no_grid_position"
    assert replay((.01,.01))["recommended_command_mm"] == 0.
    for invalid in ((2,1),(0,float("nan"))):
        with pytest.raises(ValueError):
            replay(invalid)


def test_inverse_end_relief_exact_replay_and_grid_minimum():
    from fractions import Fraction
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    def run(housing=21):
        return drawing.check_collision_fit(path,housing,13,pocket_x_mm=(-.1,200.12),end_clearance_mm=.08,
            axial_step_mm=.01,axial_uncertainty_mm=.005,axial_stroke_mm=(-.03,.04),size_end_relief=True)
    result = run()
    assert not result["combined_fit_after_axial_translation"] and result["combined_fit_after_recommended_relief"]
    assert not run(18)["combined_fit_after_recommended_relief"]
    opts = result["axial_pocket"]["relief_options"]
    for name,opt in opts.items():
        x,l,r = (Fraction(opt["exact_mm"][k]) for k in ("command","left_outward","right_outward"))
        assert x%Fraction(".01")==0
        assert x-Fraction(".035") >= Fraction("-.020")-l
        assert x+Fraction(".045") <= Fraction(".040")+r
        assert name!="left_only" or r==0
        assert name!="right_only" or l==0
    costs = [max(0,.015-i*.01)+max(0,i*.01+.005) for i in range(-10,11)]
    assert opts["minimum_total"]["total_mm"] == pytest.approx(min(costs))
    miss = drawing._end_stop_relief(Fraction(".003"),Fraction(".004"),.01,0,(0,0))
    assert miss["minimum_total"]["left_outward_mm"]==.003
    assert miss["right_only"]["right_outward_mm"]==.006


def test_quantized_end_relief_matches_brute_force():
    from fractions import Fraction
    from itertools import product

    for l,r,g,q,cap_l,cap_r in product((-3,2,6),(-2,1,5),(2,3),(2,5),(0,7),(3,8)):
        out = drawing._quantized_relief(Fraction(l),Fraction(r),g,0,(0,0),q,(cap_l,cap_r))
        possibilities = [(a+b,a,x) for a in range(0,cap_l+1,q) for b in range(0,cap_r+1,q)
                         for x in range(-30,31) if x%g==0 and l-a<=x<=r+b]
        assert out["feasible"] == bool(possibilities)
        if possibilities:
            best = min(possibilities)
            assert (out["total_mm"],out["left_outward_mm"],out["command_mm"]) == best
    tiny = drawing._quantized_relief(Fraction(17,1000),Fraction(-6,1000),.01,0,(0,0),1e-12,(.02,.015))
    assert tiny["feasible"] and tiny["total_mm"] == pytest.approx(.023)


def test_quantized_end_relief_loaded_caps(tmp_path):
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    path = tmp_path/"loaded.urdf"
    drawing.export_collision_urdf(data,path,manufacturing_envelope=True,center_offset_um=50,
                                  tilt_deg=.05,max_error_um=5,static_bow=True)
    kwargs = dict(pocket_x_mm=(-.1,200.12),end_clearance_mm=.08,axial_step_mm=.01,axial_uncertainty_mm=.005,
                  axial_stroke_mm=(-.02,.03),size_end_relief=True,relief_step_mm=.005,max_right_relief_mm=.015)
    out = drawing.check_collision_fit(path,19.7,13.9,.08,max_left_relief_mm=.020,**kwargs)
    cut = out["axial_pocket"]["quantized_relief"]
    assert out["combined_fit_after_recommended_relief"] and (cut["left_steps"],cut["right_steps"],cut["command_mm"])==(4,2,0.)
    failure = drawing.check_collision_fit(path,19.7,13.9,.08,max_left_relief_mm=.015,**kwargs)
    assert not failure["combined_fit_after_recommended_relief"]


def test_toleranced_relief_matches_exhaustive_active_and_uncut_ends():
    from fractions import Fraction
    from itertools import product

    for l,r,g,q,cl,cr,el,er in product((-2,4),(-1,3),(2,3),(2,4),(0,7),(2,9),(0,3),(0,1)):
        out = drawing._toleranced_relief(Fraction(l),Fraction(r),g,0,(0,0),q,(cl,cr),(el,er))
        choices = [(a+b,a,x) for a in range(0,cl+1,q) for b in range(0,cr+1,q)
                   if (not a or a+el<=cl) and (not b or b+er<=cr)
                   for x in range(-24,25) if x%g==0 and
                   l-max(0,a-el)<=x<=r+max(0,b-er)]
        assert out["feasible"] == bool(choices)
        if choices:
            assert (out["total_mm"],out["left_outward_mm"],out["command_mm"])==min(choices)
            if out["left_steps"]==0:
                assert out["actual_left_range_mm"]==[0,0]
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    for invalid in (-.001,float("inf")):
        with pytest.raises(ValueError):
            drawing.check_collision_fit(path,20,14,pocket_x_mm=(0,201),size_end_relief=True,
                                        axial_stroke_mm=(0,0),relief_step_mm=.005,left_cut_error_mm=invalid)


def test_pocket_plane_tolerance_matches_direct_inward_corner():
    from fractions import Fraction
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(end_clearance_mm=.08,axial_step_mm=.01,axial_uncertainty_mm=.005,
                axial_stroke_mm=(-.02,.03),size_end_relief=True,relief_step_mm=.005,
                left_cut_error_mm=.002,right_cut_error_mm=.001,max_left_relief_mm=.027,max_right_relief_mm=.016)
    model = drawing.check_collision_fit(path,19.7,13.9,pocket_x_mm=(-.1,200.12),
                                        left_plane_tolerance_mm=.003,right_plane_tolerance_mm=.004,**spec)
    direct = drawing.check_collision_fit(path,19.7,13.9,pocket_x_mm=(-.097,200.116),**spec)
    for field in ("positioning","relief_options","quantized_relief","translation_interval_exact_mm","nominal_position_passes"):
        assert model["axial_pocket"][field]==direct["axial_pocket"][field]
    plane = model["axial_pocket"]["plane_location"]
    assert list(map(Fraction,plane["nominal_gaps_exact_mm"]))==[Fraction(".1"),Fraction(".12")]
    assert list(map(Fraction,plane["worst_inward_gaps_exact_mm"]))==[Fraction(".097"),Fraction(".116")]
    for v in (-.001,float("nan")):
        with pytest.raises(ValueError):
            drawing.check_collision_fit(path,19.7,13.9,pocket_x_mm=(0,201),left_plane_tolerance_mm=v)


def test_diameter_tolerances_and_rounded_nominal_design_boundaries():
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    path = data/"transfer-shaft-collision.urdf"
    kwargs = dict(radial_clearance_mm=.08,housing_diameter_tolerance_mm=.02,pin_diameter_tolerance_mm=.03,
                  pocket_x_mm=(-.2,200.2),axial_stroke_mm=(0,.01),size_end_relief=True)
    initial = drawing.check_collision_fit(path,20,14,**kwargs)
    design = initial["diameter_fit"]
    h,p = design["minimum_nominal_housing_bore_mm"],design["maximum_nominal_pin_diameter_mm"]
    exact = drawing.check_collision_fit(path,h,p,**kwargs)
    assert exact["passes"] and exact["combined_fit_after_recommended_relief"]
    for housing,pin,side in ((math.nextafter(h,-math.inf),p,"housing"),(h,math.nextafter(p,math.inf),"pin")):
        failed = drawing.check_collision_fit(path,housing,pin,**kwargs)
        assert failed["diameter_fit"]["nominal_passes"] and failed["limiting_interfaces"]==[side]
        assert not failed["combined_fit_after_axial_translation"] and not failed["combined_fit_after_recommended_relief"]
    for value in (-.01,float("nan"),14):
        with pytest.raises(ValueError):
            drawing.check_collision_fit(path,20,14,pin_diameter_tolerance_mm=value)


def test_mating_axis_offsets_apply_once_to_each_interface_and_inverse():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    settings = dict(radial_clearance_mm=.08,housing_diameter_tolerance_mm=.005,pin_diameter_tolerance_mm=.010,
                    pocket_x_mm=(-.2,200.2),axial_stroke_mm=(0,.01),size_end_relief=True)
    concentric = drawing.check_collision_fit(path,20,14,**settings)["diameter_fit"]
    settings.update(housing_axis_offset_mm=.003,pin_axis_offset_mm=.002)
    fit = drawing.check_collision_fit(path,20,14,**settings)["diameter_fit"]
    h,p = fit["minimum_nominal_housing_bore_mm"],fit["maximum_nominal_pin_diameter_mm"]
    assert h-concentric["minimum_nominal_housing_bore_mm"] == pytest.approx(.006)
    assert concentric["maximum_nominal_pin_diameter_mm"]-p == pytest.approx(.004)
    assert drawing.check_collision_fit(path,h,p,**settings)["passes"]
    for dh,dp,side in ((math.nextafter(h,-math.inf),p,"housing"),(h,math.nextafter(p,math.inf),"pin")):
        fail = drawing.check_collision_fit(path,dh,dp,**settings)
        assert fail["limiting_interfaces"]==[side] and not fail["combined_fit_after_recommended_relief"]
    for value in (float("inf"),-.01):
        with pytest.raises(ValueError):
            drawing.check_collision_fit(path,20,14,housing_axis_offset_mm=value)


def test_tilted_mating_axes_include_projected_pin_and_stroked_box_extents():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    settings = dict(pocket_x_mm=(0,200),axial_stroke_mm=(-1,2),axial_uncertainty_mm=.25,
                    size_end_relief=True,housing_axis_tilt_deg=.1,pin_axis_tilt_deg=.2,mating_axis_pivot_x_mm=0)
    fit = drawing.check_collision_fit(path,21,12,.08,**settings)
    tilt = fit["mating_axis_tilt"]
    lever = tilt["maximum_axial_lever_mm"]
    assert tilt["swept_x_mm"][1]>=202.25 and lever==max(map(abs,tilt["swept_x_mm"]))
    h = fit["diameter_fit"]["minimum_nominal_housing_bore_mm"]
    p = fit["diameter_fit"]["maximum_nominal_pin_diameter_mm"]
    assert h==pytest.approx(fit["circumscribed_diameter_mm"]+2*(.08+lever*math.tan(math.radians(.1))))
    assert p==pytest.approx((fit["open_diameter_mm"]-2*(.08+lever*math.tan(math.radians(.2))))*math.cos(math.radians(.2)))
    assert drawing.check_collision_fit(path,h,p,.08,**settings)["combined_fit_after_recommended_relief"]
    assert not drawing.check_collision_fit(path,h,math.nextafter(p,math.inf),.08,**settings)["combined_fit_after_recommended_relief"]
    for invalid in (dict(pin_axis_tilt_deg=.1),dict(mating_axis_pivot_x_mm=0),
                    dict(mating_axis_pivot_x_mm=0,housing_axis_tilt_deg=90),
                    dict(mating_axis_pivot_x_mm=float("nan"),pin_axis_tilt_deg=0)):
        with pytest.raises(ValueError):
            drawing.check_collision_fit(path,21,12,**invalid)


def test_independent_mating_tilt_sizing_replays_both_rounded_boundaries():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=17.,pocket_x_mm=(-2,202),axial_stroke_mm=(-4,3),
                axial_uncertainty_mm=.25,housing_diameter_tolerance_mm=.01,pin_axis_offset_mm=.05)
    fit = drawing.check_collision_fit(path,20,13,.08,size_mating_axis_tilts=True,**spec)
    sizing = fit["mating_axis_tilt"]["sizing"]
    for side,case in sizing.items():
        limit = case["maximum_supported_deg"]
        assert case["zero_tilt_passes"] and limit>0
        assert math.nextafter(limit,math.inf)==case["next_failing_deg"]
        for angle,key in ((limit,"threshold_margin_mm"),(case["next_failing_deg"],"next_margin_mm")):
            replay = drawing.check_collision_fit(path,20,13,.08,**spec,**{side+"_axis_tilt_deg":angle})
            assert replay["remaining_radial_margin_mm"][side]==case[key]
        assert case["threshold_margin_mm"]>=0>case["next_margin_mm"]
    failed = drawing.check_collision_fit(path,10,13,.08,size_mating_axis_tilts=True,**spec)
    assert failed["mating_axis_tilt"]["sizing"]["housing"]["maximum_supported_deg"] is None
    assert failed["mating_axis_tilt"]["sizing"]["pin"]==sizing["pin"]
    with pytest.raises(ValueError):
        drawing.check_collision_fit(path,20,13,size_mating_axis_tilts=True)


@pytest.mark.parametrize(("window","chosen"), [((75,90),90),((75,125),100),((120,130),120),((150,150),150)])
def test_mating_axis_pivot_window_and_direct_replay(window,chosen):
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(pocket_x_mm=(-1,201),axial_stroke_mm=(-.1,.1),axial_uncertainty_mm=.05,
                housing_diameter_tolerance_mm=.005,pin_axis_offset_mm=.002)
    fit = drawing.check_collision_fit(path,20,13,.08,mating_axis_pivot_x_mm=100,mating_pivot_window_mm=window,**spec)
    base = fit["mating_axis_tilt"]
    design = base["pivot_design"]
    assert design["recommended_pivot_x_mm"]==chosen
    assert design["lever_reduction_mm"]==-abs(100-chosen)
    replay = drawing.check_collision_fit(path,20,13,.08,mating_axis_pivot_x_mm=chosen,size_mating_axis_tilts=True,**spec)
    assert replay["mating_axis_tilt"]["sizing"]==design["sizing"]
    for bad in ((3,2),(0,float("nan")),(1,)):
        with pytest.raises(ValueError):
            drawing.check_collision_fit(path,20,13,mating_axis_pivot_x_mm=100,mating_pivot_window_mm=bad)


def test_required_tilt_pivot_interval_replays_and_flags_blockers():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(pocket_x_mm=(-1,201),axial_stroke_mm=(-.1,.1),axial_uncertainty_mm=.05,
                housing_diameter_tolerance_mm=.005,pin_axis_offset_mm=.002,housing_axis_tilt_deg=.1,pin_axis_tilt_deg=.1)
    def study(h,p,**changes):
        settings = dict(spec,**changes)
        result = drawing.check_collision_fit(path,h,p,.08,mating_pivot_window_mm=(-200,400),
                                            mating_axis_pivot_x_mm=20,size_mating_pivot_interval=True,**settings)
        return result["mating_axis_tilt"]["pivot_design"]["required_tilt_interval"]
    fit = study(20.2,13.6)
    assert fit["feasible"]
    for side,data in fit["interfaces"].items():
        left,right = data["interval_mm"]
        for x in (left,right,math.nextafter(left,-math.inf),math.nextafter(right,math.inf)):
            replay = drawing.check_collision_fit(path,20.2,13.6,.08,mating_axis_pivot_x_mm=x,**spec)
            assert (replay["remaining_radial_margin_mm"][side]>=0)==(left<=x<=right)
    assert study(10,13.6)["blocking_interfaces"]==["housing"]
    assert study(20.2,13.6,housing_axis_tilt_deg=0,pin_axis_tilt_deg=0)["interval_mm"]==[-200,400]
    with pytest.raises(ValueError):
        drawing.check_collision_fit(path,20,13,size_mating_pivot_interval=True)


def test_pivot_grid_tolerance_origin_tie_and_clearance_replay():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=20,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0.,pin_axis_tilt_deg=0.)
    def study(**options):
        base = dict(pivot_grid_step_mm=5,pivot_grid_origin_mm=2.5,pivot_location_tolerance_mm=2.5)
        fit = drawing.check_collision_fit(path,20,13,.08,mating_pivot_window_mm=(95,105),
                                         size_mating_pivot_interval=True,**spec,**(base|options))
        return fit["mating_axis_tilt"]["pivot_design"]["placement"]
    fit = study()
    assert fit["robust_nominal_interval_mm"]==[97.5,102.5]
    grid = fit["grid"]
    assert grid["count"]==2 and grid["coordinate_extents_mm"]==[97.5,102.5]
    assert grid["recommended_x_mm"]==97.5 and grid["index_interval"]==[19,20]
    worst = drawing.check_collision_fit(path,20,13,.08,size_mating_axis_tilts=True,**(spec|dict(mating_axis_pivot_x_mm=95)))
    assert grid["worst_case_tilt_sizing"]==worst["mating_axis_tilt"]["sizing"]
    assert study(pivot_location_tolerance_mm=5)["status"]=="no_grid_point"
    assert study(pivot_location_tolerance_mm=5.01)["status"]=="location_tolerance_infeasible"
    for change in (dict(pivot_location_tolerance_mm=-1),dict(pivot_grid_step_mm=0),dict(pivot_grid_origin_mm=float("inf"))):
        with pytest.raises(ValueError):
            study(**change)


def test_mounting_keepouts_split_grid_include_contact_and_merge_overlaps():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=20,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(80,120),size_mating_pivot_interval=True,
                pivot_grid_step_mm=5,pivot_location_tolerance_mm=1)
    def study(exclusions):
        fit = drawing.check_collision_fit(path,20,13,.08,**spec,pivot_keepouts_mm=exclusions)
        return fit["mating_axis_tilt"]["pivot_design"]["placement"]
    # Nominal grid 85,90,...,115. Points at 95 and 105 touch exclusions.
    picked = study([(102,104),(96,100),(99,103),(-1,0)])["grid"]
    assert picked["remaining_index_ranges"]==[[17,18],[22,23]]
    assert picked["index_interval"] is None and picked["count"]==4 and picked["excluded_count"]==3
    assert picked["recommended_x_mm"]==90
    assert study([(0,200)])["status"]=="all_grid_points_excluded"
    assert study([(101.1,101.2)])["grid"]["count"]==7
    for bad in ([(2,1)],[(0,float("inf"))],[(1,)]):
        with pytest.raises(ValueError):
            study(bad)


def test_bracket_overhangs_apply_to_window_and_keepouts_only():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=20,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(90,110),size_mating_pivot_interval=True,
                pivot_grid_step_mm=1,pivot_location_tolerance_mm=1,pivot_keepouts_mm=[(99,100)])
    def design(overhangs):
        result = drawing.check_collision_fit(path,20,13,.08,pivot_bracket_overhangs_mm=overhangs,**spec)
        return result["mating_axis_tilt"]["pivot_design"]
    result = design((2,4))
    assert result["required_tilt_interval"]==design(None)["required_tilt_interval"]
    placed = result["placement"]
    assert placed["grid"]["remaining_index_ranges"]==[[93,93],[104,105]]
    assert placed["grid"]["recommended_x_mm"]==104
    assert placed["bracket"]["actual_extent_mm"]==[101,109]
    assert placed["bracket"]["limiting_boundaries"]==["window_right","keepout_0"]
    assert placed["bracket"]["minimum_gap_mm"]==1
    assert design((10,10))["placement"]["status"]=="bracket_window_infeasible"
    assert design((0,0))["placement"]["grid"]==design(None)["placement"]["grid"]
    with pytest.raises(ValueError):
        design((-1,2))


def test_bracket_service_gap_equal_at_window_and_keepout_and_adjacent_rejection():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=20,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(90,110),size_mating_pivot_interval=True,
                pivot_grid_step_mm=1,pivot_location_tolerance_mm=1,pivot_keepouts_mm=[(99,100)],
                pivot_bracket_overhangs_mm=(2,4))
    def study(clearance):
        result = drawing.check_collision_fit(path,20,13,.08,pivot_service_clearance_mm=clearance,**spec)
        return result["mating_axis_tilt"]["pivot_design"]["placement"]
    equal = study(1)
    assert equal["grid"]["remaining_index_ranges"]==[[104,104]]
    assert equal["bracket"]["minimum_residual_gap_mm"]==0
    assert equal["bracket"]["limiting_boundaries"]==["window_right","keepout_0"]
    assert study(math.nextafter(1,math.inf))["grid"]["count"]==0
    assert study(0)["grid"]==study(None)["grid"]
    for bad in (-1,float("nan")):
        with pytest.raises(ValueError):
            study(bad)


def test_inverse_grid_service_clearance_matches_exhaustive_design_and_replays():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=20,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(75,125),size_mating_pivot_interval=True,pivot_grid_step_mm=2,
                pivot_location_tolerance_mm=1,pivot_bracket_overhangs_mm=(1,3),size_pivot_service_clearance=True)
    for obstacles in ([],[(96,101),(99,104),(107,107)],[(75,125)],[(78,78),(83,125)]):
        def study(reserve):
            result = drawing.check_collision_fit(path,20,13,.08,pivot_keepouts_mm=obstacles,pivot_service_clearance_mm=reserve,**spec)
            return result["mating_axis_tilt"]["pivot_design"]["placement"]
        inverse = study(100)["service_clearance_sizing"]
        options = []
        for x in range(76,126,2):
            a,b = x-2,x+4
            if a<75 or b>125 or any(a<=hi and b>=lo for lo,hi in obstacles):
                continue
            gap = min([a-75,125-b]+[max(lo-b,a-hi) for lo,hi in obstacles])
            options.append((gap,-abs(x-100),-x))
        assert inverse["feasible"]==bool(options)
        if options:
            gap,_,minus_x = max(options)
            assert inverse["maximum_service_clearance_mm"]==gap and inverse["recommended_x_mm"]==-minus_x
            assert study(gap)["grid"]["count"]>0
            assert study(math.nextafter(gap,math.inf))["grid"]["count"]==0
    tiny_step = spec|dict(pivot_grid_step_mm=1e-14)
    result = drawing.check_collision_fit(path,20,13,.08,**tiny_step)
    assert result["mating_axis_tilt"]["pivot_design"]["placement"]["service_clearance_sizing"]["maximum_service_clearance_mm"]==22


def test_maximum_mounting_tolerance_replays_closed_and_open_limits():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    common = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                  mating_pivot_window_mm=(90,110),size_mating_pivot_interval=True,pivot_grid_step_mm=100,
                  pivot_keepouts_mm=[(105,106)],pivot_bracket_overhangs_mm=(1,1))
    def study(gap,error):
        fit = drawing.check_collision_fit(path,20,13,.08,pivot_location_tolerance_mm=error,pivot_service_clearance_mm=gap,
                                         size_pivot_location_tolerance=True,**common)
        return fit["mating_axis_tilt"]["pivot_design"]["placement"]
    for gap,limit in ((0,math.nextafter(4.,0.)),(.125,3.875)):
        sizing = study(gap,6)["location_tolerance_sizing"]
        assert sizing["maximum_tolerance_mm"]==limit and sizing["recommended_x_mm"]==100
        assert study(gap,limit)["status"]=="feasible"
        assert sizing["next_failing_mm"]==math.nextafter(limit,math.inf)
        assert study(gap,sizing["next_failing_mm"])["status"]==sizing["next_status"]!="feasible"
    assert study(10,0)["location_tolerance_sizing"]["maximum_tolerance_mm"] is None


def test_pivot_shop_tolerance_selection_replays_each_distinct_option():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(90,110),size_mating_pivot_interval=True,pivot_grid_step_mm=100,
                pivot_keepouts_mm=[(105,106)],pivot_bracket_overhangs_mm=(1,1),pivot_service_clearance_mm=.125)
    def placement(**options):
        fit = drawing.check_collision_fit(path,20,13,.08,**spec,**options)
        return fit["mating_axis_tilt"]["pivot_design"]["placement"]
    report = placement(pivot_shop_tolerances_mm=[4,3.875,3.5,3.875],pivot_location_tolerance_mm=4)
    assert report["grid"]["count"]==0
    catalog = report["shop_tolerance_selection"]
    assert catalog["selected"]["tolerance_mm"]==3.875
    assert [row["tolerance_mm"] for row in catalog["candidates"]]==[3.5,3.875,4]
    for row in catalog["candidates"]:
        direct = placement(pivot_location_tolerance_mm=row["tolerance_mm"])
        assert (row["status"],row["available_count"],row["recommended_x_mm"])==(
            direct["status"],direct["grid"]["count"],direct["grid"].get("recommended_x_mm"))
    assert placement(pivot_shop_tolerances_mm=[4,5])["shop_tolerance_selection"]["selected"] is None
    for invalid in ([],[-1],[True],[float("nan")]):
        with pytest.raises(ValueError):
            placement(pivot_shop_tolerances_mm=invalid)


def test_shop_clearance_witnesses_identify_both_directions_and_zero():
    from fractions import Fraction

    def verify(t):
        return drawing._shop_gap_verification(Fraction(10),t,(0,20),(2,3),[(15,17),(4,6)],.25)
    result = verify(1)
    assert result["minimum_gap_mm"]==1 and result["remaining_margin_mm"]==.75
    assert result["witnesses"]==[
        dict(boundary="keepout_1",location_error_mm=-1,actual_pivot_x_mm=9,bracket_extent_mm=[7,12]),
        dict(boundary="keepout_0",location_error_mm=1,actual_pivot_x_mm=11,bracket_extent_mm=[9,14])]
    assert len(verify(0)["witnesses"])==2


def test_bracket_shop_selection_with_independent_manufacturing_overhangs():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(90,110),size_mating_pivot_interval=True,pivot_grid_step_mm=100,
                pivot_keepouts_mm=[(105,106)],pivot_service_clearance_mm=1,pivot_shop_tolerances_mm=[2,2.5,3],
                size_pivot_location_tolerance=True,size_pivot_service_clearance=True)
    def study(overhangs,oversize=None):
        fit = drawing.check_collision_fit(path,20,13,.08,**spec,pivot_bracket_overhangs_mm=overhangs,pivot_overhang_oversize_mm=oversize)
        return fit["mating_axis_tilt"]["pivot_design"]["placement"]
    robust = study((1,1),(.2,.3))
    replay = study((1.2,1.3))
    for field in ("shop_tolerance_selection","location_tolerance_sizing","service_clearance_sizing"):
        assert robust[field]==replay[field]
    assert robust["bracket"]["maximum_overhangs_mm"]==[1.2,1.3]
    selected = robust["shop_tolerance_selection"]["selected"]
    assert selected["tolerance_mm"]==2.5 and selected["service_gap_verification"]["minimum_gap_mm"]==1.2
    assert study((1,1),(0,0))["shop_tolerance_selection"]==study((1,1))["shop_tolerance_selection"]
    for bad in ((-.1,0),(0,float("nan")),(.1,)):
        with pytest.raises(ValueError):
            study((1,1),bad)


def test_shop_selection_for_independently_translating_channel_boundaries():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(80,120),size_mating_pivot_interval=True,pivot_grid_step_mm=100,
                pivot_bracket_overhangs_mm=(1,1),pivot_service_clearance_mm=1,pivot_shop_tolerances_mm=[1,2,3],
                size_pivot_location_tolerance=True,size_pivot_service_clearance=True)
    def study(pairs,errors):
        fit = drawing.check_collision_fit(path,20,13,.08,**spec,pivot_keepouts_mm=pairs,pivot_keepout_tolerances_mm=errors)
        return fit["mating_axis_tilt"]["pivot_design"]["placement"]
    nominal = [(105,106),(92,95)]
    robust = study(nominal,[1,1])
    direct = study([(104,107),(91,96)],None)
    assert robust["location_tolerance_sizing"]==direct["location_tolerance_sizing"]
    assert robust["service_clearance_sizing"]==direct["service_clearance_sizing"]
    selected = robust["shop_tolerance_selection"]["selected"]
    assert selected["tolerance_mm"]==2
    witnesses = selected["service_gap_verification"]["witnesses"]
    assert [(w["keepout_location_error_mm"],w["actual_keepout_extent_mm"]) for w in witnesses]==[(1,[93,96]),(-1,[104,105])]
    assert study(nominal,[0,0])["shop_tolerance_selection"]["selected"]["tolerance_mm"]==3
    for invalid in ([1],[1,-1],[0,float("nan")]):
        with pytest.raises(ValueError):
            study(nominal,invalid)


def test_selected_mount_channel_tolerance_sizing_replays_opposite_sides():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(90,110),size_mating_pivot_interval=True,pivot_grid_step_mm=100,
                pivot_bracket_overhangs_mm=(1,2),pivot_shop_tolerances_mm=[1],pivot_keepouts_mm=[(107,109),(91,95)])
    def run(errors,clearance):
        fit = drawing.check_collision_fit(path,20,13,.08,**spec,pivot_keepout_tolerances_mm=errors,
                                         pivot_service_clearance_mm=clearance,size_shop_keepout_tolerances=True)
        return fit["mating_axis_tilt"]["pivot_design"]["placement"]["shop_tolerance_selection"]["selected"]
    for reserve in (0,1):
        sizing = run([0,0],reserve)["keepout_tolerance_sizing"]
        bounds = [s["maximum_symmetric_error_mm"] for s in sizing]
        assert bounds==([math.nextafter(4.,0),math.nextafter(3.,0)] if reserve==0 else [3,2])
        assert [s["limiting_channel_edge"] for s in sizing]==["left","right"]
        assert run(bounds,reserve) is not None
        for i,s in enumerate(sizing):
            failed = bounds.copy()
            failed[i] = s["next_error_mm"]
            assert s["replay_passes"] and not s["next_passes"] and run(failed,reserve) is None


def test_common_channel_shop_frontier_matches_independent_pair_trials():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(90,110),size_mating_pivot_interval=True,pivot_grid_step_mm=100,
                pivot_bracket_overhangs_mm=(1,1),pivot_service_clearance_mm=1,pivot_keepouts_mm=[(105,110),(91,94)])
    def study(**options):
        return drawing.check_collision_fit(path,20,13,.08,**spec,**options)["mating_axis_tilt"]["pivot_design"]["placement"]
    report = study(pivot_shop_tolerances_mm=[1,2,3,1],pivot_channel_shop_tolerances_mm=[0,1,2,4,1])
    pairs = report["joint_shop_tolerance_comparison"]
    assert len(pairs["candidates"])==12
    for row in pairs["candidates"]:
        direct = study(pivot_location_tolerance_mm=row["shop_tolerance_mm"],pivot_keepout_tolerances_mm=[row["common_channel_tolerance_mm"]]*2)
        assert (row["status"],row["available_count"])==(direct["status"],direct["grid"]["count"])
        if row["available_count"]:
            evidence = row["service_gap_verification"]
            # Fixed grid point 100 mm. Right channel at 105 mm is the closer side.
            assert evidence["minimum_gap_mm"]==4-row["shop_tolerance_mm"]-row["common_channel_tolerance_mm"]
            assert evidence["remaining_margin_mm"]==evidence["minimum_gap_mm"]-1
            assert [(w["boundary"],w["location_error_mm"],w["keepout_location_error_mm"])
                    for w in evidence["witnesses"]]==[("keepout_0",row["shop_tolerance_mm"],-row["common_channel_tolerance_mm"])]
        else:
            assert "service_gap_verification" not in row
    assert [(r["shop_tolerance_mm"],r["common_channel_tolerance_mm"]) for r in pairs["frontier"]]==[(1,2),(2,1),(3,0)]
    assert study(pivot_shop_tolerances_mm=[4],pivot_channel_shop_tolerances_mm=[1])["joint_shop_tolerance_comparison"]["frontier"]==[]
    with pytest.raises(ValueError):
        study(pivot_shop_tolerances_mm=[1],pivot_channel_shop_tolerances_mm=[float("inf")])


def test_additional_shop_margin_reselects_mount_and_preserves_primary_frontier():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    settings = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                    mating_pivot_window_mm=(80,120),size_mating_pivot_interval=True,pivot_grid_step_mm=5,
                    pivot_keepouts_mm=[(102,106)],pivot_shop_tolerances_mm=[.5,1],pivot_channel_shop_tolerances_mm=[.25,.5])
    def replay(gap,extra=None):
        raw = drawing.check_collision_fit(path,20,13,.08,pivot_service_clearance_mm=gap,
                                         shop_additional_service_margin_mm=extra,**settings)
        return raw["mating_axis_tilt"]["pivot_design"]["placement"]["joint_shop_tolerance_comparison"]
    result = replay(.5,.001)
    constrained = result.pop("with_additional_margin")
    assert result==replay(.5)
    assert constrained["frontier"]==replay(.501)["frontier"]
    assert result["frontier"][0]["recommended_x_mm"]==100
    assert constrained["frontier"][0]["recommended_x_mm"]==95
    assert constrained["frontier"][0]["service_gap_verification"]["remaining_margin_mm"]==4.999
    assert replay(.5,100)["with_additional_margin"]["frontier"]==[]
    with pytest.raises(ValueError):
        replay(.5,-1)


def test_extra_margin_design_compares_all_mounts_and_replays_boundaries():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(80,120),size_mating_pivot_interval=True,pivot_grid_step_mm=5,
                pivot_keepouts_mm=[(102,106)],pivot_shop_tolerances_mm=[1,10],
                pivot_channel_shop_tolerances_mm=[.5],size_shop_additional_margin=True)
    def report(base):
        fit = drawing.check_collision_fit(path,20,13,.08,pivot_service_clearance_mm=base,**spec)
        return fit["mating_axis_tilt"]["pivot_design"]["placement"]["joint_shop_tolerance_comparison"]["candidates"]
    chosen,missing = report(.5)
    assert chosen["recommended_x_mm"]==100
    sizing = chosen["additional_margin_sizing"]
    recommended = chosen["angular_alignment"]
    optimized = sizing["angular_alignment"]
    assert recommended["worst_lever_mm"]==102 and optimized["worst_lever_mm"]==112
    assert recommended["minimum_headroom_deg"]>optimized["minimum_headroom_deg"]
    for x,alignment in ((100,recommended),(90,optimized)):
        # Both extrema of this symmetric ±1 mm mounting error are physically reachable.
        direct = [drawing.check_collision_fit(path,20,13,.08,pocket_x_mm=(-1,201),
                  mating_axis_pivot_x_mm=x+shift,size_mating_axis_tilts=True)["mating_axis_tilt"]["sizing"]
                  for shift in (-1,1)]
        for side,values in alignment["interfaces"].items():
            assert values["maximum_supported_deg"]==min(case[side]["maximum_supported_deg"] for case in direct)
    assert sizing["governing_x_mm"]==90
    assert sizing["maximum_gap_mm"]==9 and sizing["maximum_extra_margin_mm"]==8.5
    assert sizing["limiting_boundaries"]==["window_left"] and sizing["replay_count"]==1 and sizing["next_count"]==0
    assert missing["additional_margin_sizing"]["maximum_extra_margin_mm"] is None
    fail = report(9.25)[0]["additional_margin_sizing"]
    assert not fail["feasible"] and fail["base_shortfall_mm"]==.25


def test_shop_angular_margin_qualifies_both_interfaces_at_service_feasible_mount():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(90,110),size_mating_pivot_interval=True,pivot_grid_step_mm=100,
                pivot_keepouts_mm=[(105,109)],pivot_shop_tolerances_mm=[1,2],pivot_channel_shop_tolerances_mm=[1,2])
    def run(**params):
        return drawing.check_collision_fit(path,20,13,.08,**spec,**params)["mating_axis_tilt"]["pivot_design"]["placement"]["joint_shop_tolerance_comparison"]
    baseline = run()
    row = next(r for r in baseline["candidates"] if r["shop_tolerance_mm"]==1 and r["available_count"])
    boundary = row["angular_alignment"]["minimum_headroom_deg"]
    qualified = run(shop_angular_headroom_deg=boundary,shop_additional_service_margin_mm=1)
    assert [(r["shop_tolerance_mm"],r["common_channel_tolerance_mm"]) for r in qualified["with_angular_headroom"]["frontier"]]==[(1,2)]
    assert qualified["with_additional_margin"]["with_angular_headroom"]["frontier"]
    assert not run(shop_angular_headroom_deg=math.nextafter(boundary,math.inf))["with_angular_headroom"]["frontier"]
    with pytest.raises(ValueError):
        run(shop_angular_headroom_deg=-1)


def test_angle_constrained_gap_sizing_finds_a_different_optimal_grid_point():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(80,120),size_mating_pivot_interval=True,pivot_grid_step_mm=5,
                pivot_keepouts_mm=[(102,106)],pivot_shop_tolerances_mm=[1],pivot_channel_shop_tolerances_mm=[.5],
                size_shop_additional_margin=True,pivot_service_clearance_mm=.5)
    threshold = min(r["maximum_supported_deg"] for r in drawing.check_collision_fit(
        path,20,13,.08,mating_axis_pivot_x_mm=94,size_mating_axis_tilts=True,pocket_x_mm=(-1,201)
    )["mating_axis_tilt"]["sizing"].values())
    result = drawing.check_collision_fit(path,20,13,.08,**spec,shop_angular_headroom_deg=threshold)
    raw = result["mating_axis_tilt"]["pivot_design"]["placement"]["joint_shop_tolerance_comparison"]["candidates"][0]
    sizing = raw["additional_margin_sizing"]
    assert sizing["governing_x_mm"]==90 and sizing["maximum_extra_margin_mm"]==8.5
    limited = sizing["with_angular_headroom"]
    assert limited["recommended_x_mm"]==95 and limited["maximum_extra_margin_mm"]==5
    assert limited["service_gap_verification"]["minimum_gap_mm"]==5.5
    assert limited["angular_alignment"]["minimum_headroom_deg"]==threshold
    assert not limited["next_passes"] and limited["next_extra_mm"]==math.nextafter(5.,math.inf)


def test_grid_origin_allowance_preserves_index_and_original_channel_side():
    from fractions import Fraction
    def alignment(x,shop):
        maximum = float(12-abs(x-Fraction(10))-Fraction(str(shop)))
        return {"interfaces":{side:{"maximum_supported_deg":maximum,"required_deg":0}
                              for side in ("housing","pin")}}
    result = drawing._mount_origin_allowance(Fraction(10),1,(0,20),(1,2),[(Fraction(15),Fraction(16))],
                                             Fraction(2),alignment,10)
    assert result["maximum_symmetric_error_mm"]==0
    neg,pos = result["sides"]["negative"],result["sides"]["positive"]
    # As in the forward angular evaluator the maximum angle is a rounded binary64 result.
    for distance,expected in ((neg["maximum_shift_magnitude_mm"],True),(neg["next_magnitude_mm"],False)):
        limit = alignment(Fraction(10)-Fraction(str(distance)),1)["interfaces"]["pin"]["maximum_supported_deg"]
        assert (limit>=10)==expected
    assert neg["next_blockers"]==["housing","pin"]
    assert pos["maximum_shift_magnitude_mm"]==0 and pos["next_blockers"]==["keepout_0"]
    # Moving beyond the far side of the channel cannot restore a continuous allowance.
    open_gap = drawing._mount_origin_allowance(Fraction(10),0,(0,100),(0,0),[(Fraction(11),Fraction(12))],
                                               Fraction(0),alignment,0)
    assert open_gap["sides"]["positive"]["maximum_shift_magnitude_mm"]==math.nextafter(1.,0.)


def test_shop_grid_origin_reserve_matches_total_error_and_preserves_component_witness():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(90,110),size_mating_pivot_interval=True,pivot_grid_step_mm=100,
                pivot_keepouts_mm=[(106,110)],pivot_channel_shop_tolerances_mm=[.25],
                size_shop_additional_margin=True,shop_angular_headroom_deg=.01,pivot_service_clearance_mm=.5)
    def row(shop,origin):
        r = drawing.check_collision_fit(path,20,13,.08,pivot_shop_tolerances_mm=[shop],shop_grid_origin_tolerance_mm=origin,**spec)
        return r["mating_axis_tilt"]["pivot_design"]["placement"]["joint_shop_tolerance_comparison"]["candidates"][0]
    reserved = row(1.25,.25)
    total = row(1.5,None)
    assert reserved["shop_tolerance_mm"]==1.25 and reserved["total_pivot_error_mm"]==1.5
    assert reserved["angular_alignment"]==total["angular_alignment"]
    for record in (reserved,reserved["additional_margin_sizing"]["with_angular_headroom"]):
        witness = record["service_gap_verification"]["witnesses"][0]
        assert witness["location_error_mm"]==1.5 and witness["grid_origin_shift_mm"]==.25
        assert witness["shop_installation_error_mm"]==1.25
    assert reserved["additional_margin_sizing"]["maximum_extra_margin_mm"]==total["additional_margin_sizing"]["maximum_extra_margin_mm"]
    assert row(1.25,0)["angular_alignment"]==row(1.25,None)["angular_alignment"]
    with pytest.raises(ValueError):
        row(1,-1)


def test_shop_datum_capacity_reselects_mount_and_replays_next_error():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(80,120),size_mating_pivot_interval=True,pivot_grid_step_mm=5,
                pivot_keepouts_mm=[(102,106)],pivot_shop_tolerances_mm=[1],pivot_channel_shop_tolerances_mm=[.5],
                shop_angular_headroom_deg=.001,pivot_service_clearance_mm=.5)
    def candidate(datum,inverse=False):
        r = drawing.check_collision_fit(path,20,13,.08,**spec,shop_grid_origin_tolerance_mm=datum,
                                       size_shop_grid_origin_tolerance=inverse)
        return r["mating_axis_tilt"]["pivot_design"]["placement"]["joint_shop_tolerance_comparison"]["candidates"][0]
    row = candidate(0,True)
    assert row["recommended_x_mm"]==100
    sizing = row["grid_origin_sizing"]
    assert sizing["recommended_x_mm"]==90 and sizing["maximum_total_datum_tolerance_mm"]==8.5
    passing = candidate(8.5)
    assert passing["meets_angular_headroom"] and passing["service_gap_verification"]==sizing["service_gap_verification"]
    assert candidate(sizing["next_tolerance_mm"])["available_count"]==0
    assert candidate(9,True)["grid_origin_sizing"]==sizing


def test_datum_frontier_matches_exhaustive_three_axis_dominance_with_ties():
    values = [[None,0.,0.,0.],[2.,1.,.5,None],[2.,2.,0.,None]]
    rows,points = [],[]
    for channel,group in enumerate(values):
        for shop,datum in enumerate(group):
            rows.append(dict(shop_tolerance_mm=shop,common_channel_tolerance_mm=channel,
                             grid_origin_sizing=dict(feasible=datum is not None,maximum_total_datum_tolerance_mm=datum,
                                                     recommended_index=shop,recommended_x_mm=shop*2)))
            if datum is not None:
                points.append((shop,channel,datum))
    expected = {p for p in points if not any(q!=p and all(b>=a for a,b in zip(p,q)) for q in points)}
    result = drawing._datum_frontier(rows[::-1])
    assert {(r["shop_tolerance_mm"],r["common_channel_tolerance_mm"],r["maximum_total_datum_tolerance_mm"]) for r in result}==expected
    assert all(r["recommended_x_mm"]==2*r["recommended_index"] for r in result)
    assert drawing._datum_frontier([])==[]


def test_offered_datum_grades_replay_at_actual_grade_and_preserve_capacity():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    common = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                  mating_pivot_window_mm=(80,120),size_mating_pivot_interval=True,pivot_grid_step_mm=5,
                  pivot_keepouts_mm=[(102,106)],pivot_shop_tolerances_mm=[1],pivot_channel_shop_tolerances_mm=[.5],
                  shop_angular_headroom_deg=.001,pivot_service_clearance_mm=.5)
    def study(**options):
        fit = drawing.check_collision_fit(path,20,13,.08,**common,**options)
        return fit["mating_axis_tilt"]["pivot_design"]["placement"]["joint_shop_tolerance_comparison"]
    baseline = study(size_shop_grid_origin_tolerance=True)
    report = study(shop_datum_grades_mm=[0,9,.5,.5])
    assert report["datum_frontier"]==baseline["datum_frontier"]
    assert report["offered_datum_grades_mm"]==[0,.5,9]
    point, = report["datum_grade_frontier"]
    forward, = study(shop_grid_origin_tolerance_mm=.5)["candidates"]
    assert point["datum_grade_mm"]==.5 and point["recommended_x_mm"]==forward["recommended_x_mm"]
    assert point["service_gap_verification"]==forward["service_gap_verification"]
    assert point["angular_alignment"]==forward["angular_alignment"]
    assert "with_reserved_datum" not in report
    for reserve,feasible in ((0.,True),(.5,True),(math.nextafter(.5,math.inf),False)):
        rated = study(shop_datum_grades_mm=[0,9,.5],shop_grid_origin_tolerance_mm=reserve)
        assert rated["datum_grade_frontier"]==[point]
        assert rated["with_reserved_datum"]==dict(required_half_width_mm=reserve,feasible=feasible,
                                                  datum_grade_frontier=[point] if feasible else [])
    assert study(shop_datum_grades_mm=[9])["datum_grade_frontier"]==[]
    assert study(shop_datum_grades_mm=[8.5])["datum_grade_frontier"][0]["datum_grade_mm"]==8.5
    with pytest.raises(ValueError):
        study(shop_datum_grades_mm=[-.1])


def test_rejected_grade_reports_governing_service_and_angular_margins():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(mating_axis_pivot_x_mm=100,pocket_x_mm=(-1,201),housing_axis_tilt_deg=0,pin_axis_tilt_deg=0,
                mating_pivot_window_mm=(80,120),size_mating_pivot_interval=True,pivot_grid_step_mm=100,
                pivot_keepouts_mm=[(105,110)],pivot_shop_tolerances_mm=[1],pivot_channel_shop_tolerances_mm=[1],
                pivot_service_clearance_mm=1,shop_grid_origin_tolerance_mm=.5)
    def report(grades,headroom=0):
        fit = drawing.check_collision_fit(path,20,13,.08,**spec,shop_datum_grades_mm=grades,shop_angular_headroom_deg=headroom)
        return fit["mating_axis_tilt"]["pivot_design"]["placement"]["joint_shop_tolerance_comparison"]["candidates"][0]
    first = report([.5,2.5])
    assert first["shop_datum_grade"]["margin_above_reserved_datum_mm"]==0
    miss = first["first_rejected_datum_grade"]
    assert miss["status"]=="no_mount_meets_gap" and miss["service_gap_verification"]["remaining_margin_mm"]==-.5
    assert [(w["shop_shift_exact_mm"],w["datum_shift_exact_mm"]) for w in miss["worst_lever_shifts"]]==[("-1","-5/2"),("1","5/2")]
    threshold = first["shop_datum_grade"]["angular_alignment"]["minimum_headroom_deg"]
    angle = report([.5,1],threshold)["first_rejected_datum_grade"]
    assert angle["status"]=="insufficient_angular_headroom"
    assert min(angle["angular_margin_after_requirement_deg"].values())<0
    assert angle["service_gap_verification"]["remaining_margin_mm"]==1


def test_single_tolerance_recovery_retains_exact_decimal_ties_and_fixed_grade():
    def item(shop,channel,cap):
        return dict(shop_tolerance_mm=shop,common_channel_tolerance_mm=channel,
                    grid_origin_sizing=dict(feasible=True,maximum_total_datum_tolerance_mm=cap))
    rows = [item(1.3,.5,.04),item(1.2,.5,.05),item(1.3,.4,.08),item(1.1,.5,.1),item(1.25,.48,.1)]
    failed = rows[0]["first_rejected_datum_grade"] = dict(datum_grade_mm=.05)
    checked = []
    def verify(s,c,g):
        checked.append((s,c,g))
        return dict(feasible=True,datum_grade_mm=g)
    drawing._grade_alternatives(rows,verify,.05)
    assert set(checked)=={(1.2,.5,.05),(1.3,.4,.05),(1.25,.48,.05)}
    objectives = failed["recovery_objectives"]
    assert objectives["fewest_edits"]==1 and len(objectives["fewest_edit_options"])==2
    assert objectives["minimum_total_tightening_mm"]==.07 and objectives["tightening_saved_mm"]==.03
    assert [v["drawing_edits"] for v in objectives["minimum_total_options"]]==[2]
    assert [v["tightening_mm"] for v in failed["nearest_single_changes"]]==[.1,.1]
    drawing._grade_alternatives(rows,verify,.06)
    assert "recovery_objectives" not in failed
    assert failed["recovery_status"]=="grade_below_requested_datum_reserve" and not failed["nearest_single_changes"]


def test_joint_tolerance_recovery_prefers_minimum_sum_and_replays_ties():
    def item(shop,channel,cap):
        return dict(shop_tolerance_mm=shop,common_channel_tolerance_mm=channel,
                    grid_origin_sizing=dict(feasible=True,maximum_total_datum_tolerance_mm=cap))
    rows = [item(1.5,.5,.03),item(1.4,.5,.04),item(1.5,.4,.04),item(1.4,.3,.05),item(1.3,.4,.06),item(1.2,.3,.07)]
    fail = rows[0]["first_rejected_datum_grade"] = dict(datum_grade_mm=.05)
    checked = []
    def verify(s,c,g):
        checked.append((s,c,g))
        return dict(feasible=True)
    drawing._grade_alternatives(rows,verify,.05)
    assert not fail["nearest_single_changes"] and fail["joint_recovery_status"]=="feasible"
    assert set(checked)=={(1.4,.3,.05),(1.3,.4,.05)}
    assert [p["total_tightening_mm"] for p in fail["nearest_joint_changes"]]==[.3,.3]
    drawing._grade_alternatives(rows[:3],verify,.05)
    assert not fail["nearest_joint_changes"] and fail["joint_recovery_status"]=="no_joint_offered_change"


def test_tied_recovery_cost_retains_single_and_double_drawing_edits():
    def row(s,c,cap):
        return dict(shop_tolerance_mm=s,common_channel_tolerance_mm=c,grid_origin_sizing=dict(feasible=True,maximum_total_datum_tolerance_mm=cap))
    rows = [row(1.4,.4,.01),row(1.2,.4,.05),row(1.3,.3,.05)]
    failed = rows[0]["first_rejected_datum_grade"] = dict(datum_grade_mm=.05)
    drawing._grade_alternatives(rows,lambda *args:dict(feasible=True),.05)
    decision = failed["recovery_objectives"]
    assert decision["tightening_saved_mm"]==0 and decision["minimum_total_tightening_mm"]==.2
    assert [r["drawing_edits"] for r in decision["minimum_total_options"]]==[1,2]
    assert len(decision["fewest_edit_options"])==1


def test_minimum_largest_revision_can_require_a_greater_total_and_retains_ties():
    def row(s,c,cap):
        return dict(shop_tolerance_mm=s,common_channel_tolerance_mm=c,grid_origin_sizing=dict(feasible=True,maximum_total_datum_tolerance_mm=cap))
    rows = [row(1.4,.4,.01),row(1.2,.4,.05),row(1.30,.34,.05),row(1.31,.31,.05),row(1.31,.32,.05)]
    failed = rows[0]["first_rejected_datum_grade"] = dict(datum_grade_mm=.05)
    drawing._grade_alternatives(rows,lambda s,c,g:dict(feasible=True,point=[s,c,g]),.05)
    decision = failed["recovery_objectives"]
    assert decision["fewest_edits"]==1 and decision["minimum_total_tightening_mm"]==.16
    assert decision["minimum_largest_tightening_mm"]==.09
    assert [r["verified_grade"]["point"] for r in decision["minimum_largest_options"]]==[[1.31,.31,.05],[1.31,.32,.05]]


def test_drawing_caps_find_previously_dominated_stock_and_respect_exact_boundaries():
    def row(s,c,cap):
        return dict(shop_tolerance_mm=s,common_channel_tolerance_mm=c,grid_origin_sizing=dict(feasible=True,maximum_total_datum_tolerance_mm=cap))
    rows = [row(1.4,.4,.01),row(1.2,.4,.05),row(1.30,.34,.05),row(1.31,.31,.05),row(1.32,.29,.05)]
    rejected = rows[0]["first_rejected_datum_grade"] = dict(datum_grade_mm=.05)
    def verified(s,c,g):
        return dict(feasible=True,point=(s,c,g),service_gap_verification=dict(remaining_margin_mm=.01),
                    angular_margin_after_requirement_deg={"housing":.001,"pin":.002})
    drawing._grade_alternatives(rows,verified,.05,(.08,.11))
    assert rejected["recovery_objectives"]["minimum_total_tightening_mm"]==.16
    constrained = rejected["with_tightening_caps"]
    chosen, = constrained["recovery_objectives"]["minimum_total_options"]
    assert chosen["verified_grade"]["point"]==(1.32,.29,.05)
    assert constrained["recovery_objectives"]["minimum_total_tightening_mm"]==.19
    drawing._grade_alternatives(rows,verified,.05,(math.nextafter(.08,0.),.11))
    assert not rejected["with_tightening_caps"]["feasible"]
    assert rejected["recovery_objectives"]["minimum_total_tightening_mm"]==.16


def test_minimum_cap_relaxation_reports_tied_repairs_with_forward_replay():
    def row(s,c,cap):
        return dict(shop_tolerance_mm=s,common_channel_tolerance_mm=c,grid_origin_sizing=dict(feasible=True,maximum_total_datum_tolerance_mm=cap))
    rows = [row(1.4,.4,.01),row(1.2,.4,.05),row(1.30,.34,.05),row(1.31,.31,.05)]
    rejected = rows[0]["first_rejected_datum_grade"] = dict(datum_grade_mm=.05)
    def verify(s,c,g):
        return dict(feasible=True,point=(s,c,g),service_gap_verification=dict(remaining_margin_mm=.01),
                    angular_margin_after_requirement_deg={"housing":.001,"pin":.002})
    drawing._grade_alternatives(rows,verify,.05,(.08,.08))
    r = rejected["with_tightening_caps"]["cap_relaxation"]
    assert r["minimum_total_increase_exact_mm"]=="1/50"
    assert {(p["bracket_cap_increase_mm"],p["channel_cap_increase_mm"]) for p in r["options"]}=={(.02,0),(.01,.01)}
    for p in r["options"]:
        caps = p["revised_bracket_cap_mm"],p["revised_channel_cap_mm"]
        drawing._grade_alternatives(rows,verify,.05,caps)
        assert rejected["with_tightening_caps"]["feasible"]
        assert p["verified_grade"]["point"]==(p["shop_tolerance_mm"],p["common_channel_tolerance_mm"],.05)
    drawing._grade_alternatives(rows,verify,.1,(.08,.08))
    assert not rejected["with_tightening_caps"]["cap_relaxation"]["feasible"]


def test_equal_relaxation_margin_labels_retain_dominated_and_equal_drawings():
    options = [dict(verified_grade=dict(service_gap_verification=dict(remaining_margin_mm=gap),
                                        angular_margin_after_requirement_deg={"housing":a,"pin":b}))
               for gap,a,b in [(1,3,2),(2,1,1),(1,2,1),(.5,2,2),(1,2,2)]]
    drawing._label_relaxation_margins(options)
    assert [v["performance_margins"]["nondominated"] for v in options]==[True,True,False,False,True]
    assert options[0]["performance_margins"]["limiting_interfaces"]==["pin"]
    assert options[1]["performance_margins"]["limiting_interfaces"]==["housing","pin"]


def test_axis_drift_allowance_uses_same_station_and_signed_tangent_difference():
    from fractions import Fraction
    lever,high,low = Fraction(100),Fraction(45),Fraction(30)
    actual = drawing._axis_drift_reserve_mm(lever,high,low)
    assert actual==pytest.approx(100*(1-1/math.sqrt(3)))
    assert drawing._axis_drift_reserve_mm(lever,low,high)==pytest.approx(-actual)
    assert drawing._axis_drift_reserve_mm(lever,high,high)==0
    assert drawing._axis_drift_reserve_mm(lever,high,Fraction(90)) is None


def test_full_radial_replay_at_shop_grade_accounts_for_actual_offset_and_inclined_pin():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(pocket_x_mm=(-1,201),housing_axis_tilt_deg=.01,pin_axis_tilt_deg=.02,
                housing_axis_offset_mm=.003,pin_axis_offset_mm=.004,housing_diameter_tolerance_mm=.005,
                pin_diameter_tolerance_mm=.01)
    result = drawing.check_collision_fit(path,20,13,.08,**spec,mating_axis_pivot_x_mm=100,
        mating_pivot_window_mm=(80,120),size_mating_pivot_interval=True,pivot_grid_step_mm=100,
        pivot_keepouts_mm=[(105,110)],pivot_shop_tolerances_mm=[1],pivot_channel_shop_tolerances_mm=[.5],
        shop_grid_origin_tolerance_mm=.25,shop_angular_headroom_deg=.001)
    point = result["mating_axis_tilt"]["pivot_design"]["placement"]["joint_shop_tolerance_comparison"]["candidates"][0]
    ifaces = point["angular_alignment"]["interfaces"]
    for side in ("housing","pin"):
        check = ifaces[side]["radial_fit_at_required_tilt"]
        forward = drawing.check_collision_fit(path,20,13,.08,**(spec|{side+"_axis_tilt_deg":check["evaluated_deg"]}),
                                               mating_axis_pivot_x_mm=98.75)
        assert check["remaining_margin_mm"]==forward["remaining_radial_margin_mm"][side]
        extra = .001
        altered = drawing.check_collision_fit(path,20,13,.08,**(spec|{side+"_axis_tilt_deg":check["evaluated_deg"],
                                                side+"_axis_offset_mm":check["total_axis_offset_mm"]+extra}),mating_axis_pivot_x_mm=98.75)
        assert altered["remaining_radial_margin_mm"][side]==pytest.approx(check["remaining_margin_mm"]-extra)


def test_diameter_repairs_replay_joint_fit_and_nearest_failing_neighbor():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(pocket_x_mm=(-1,201),mating_axis_pivot_x_mm=90.65,
                housing_axis_tilt_deg=1,pin_axis_tilt_deg=2,housing_axis_offset_mm=.004,
                pin_axis_offset_mm=.003,housing_diameter_tolerance_mm=.005,pin_diameter_tolerance_mm=.01)
    def run(h,p):
        return drawing.check_collision_fit(path,h,p,.08,**spec)
    initial = run(20,13.89)
    fix = initial["diameter_fit"]["corrections"]
    h,p = (fix[k]["corrected_diameter_mm"] for k in ("housing","pin"))
    assert h>20 and 0<p<13.89 and run(h,p)["passes"]
    assert p-13.89==pytest.approx(2*initial["remaining_radial_margin_mm"]["pin"]*math.cos(math.radians(2)))
    for side in ("housing","pin"):
        assert run(h,p)["remaining_radial_margin_mm"][side]==fix[side]["replay_radial_margin_mm"]
        assert run(h,p)["diameter_fit"]["corrections"][side]["signed_change_mm"]==0
    assert not run(fix["housing"]["next_toward_original_mm"],p)["passes"]
    assert not run(h,fix["pin"]["next_toward_original_mm"])["passes"]
    assert run(20,13.89)["diameter_fit"]["corrections"]["pin"]["feasible"]
    assert not drawing._correct_mating_diameter("pin",1,.1,-1,1)["feasible"]


def test_shop_diameter_steps_cover_both_pivot_endpoints_and_previous_steps_fail():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(pocket_x_mm=(-1,201),housing_axis_tilt_deg=.1,pin_axis_tilt_deg=.2,
                housing_axis_offset_mm=.004,pin_axis_offset_mm=.003,housing_diameter_tolerance_mm=.005,
                pin_diameter_tolerance_mm=.01)
    def run(h,p,x,**options):
        return drawing.check_collision_fit(path,h,p,.08,mating_axis_pivot_x_mm=x,**spec,**options)
    study = run(19.72,13.89,92,diameter_repair_step_mm=.001,diameter_pivot_tolerance_mm=1.35)["diameter_fit"]["shop_repair"]
    edits = study["interfaces"]
    for j,x in enumerate(study["pivot_endpoints_mm"]):
        direct = run(edits["housing"]["diameter_mm"],edits["pin"]["diameter_mm"],x)
        assert direct["passes"]
        for side in ("pin","housing"):
            assert direct["remaining_radial_margin_mm"][side]==edits[side]["endpoint_radial_margins_mm"][j]
    for side in ("pin","housing"):
        assert min(edits[side]["previous_endpoint_radial_margins_mm"])<0
    assert not run(19.72,13.89,92,diameter_repair_step_mm=20)["diameter_fit"]["shop_repair"]["interfaces"]["pin"]["feasible"]
    with pytest.raises(ValueError):
        run(19.72,13.89,92,diameter_repair_step_mm=0)


def test_shop_radial_reserve_keeps_baseline_and_full_forward_replay():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    spec = dict(pocket_x_mm=(-1,201),housing_axis_tilt_deg=.1,pin_axis_tilt_deg=.2,
                housing_axis_offset_mm=.004,pin_axis_offset_mm=.003,housing_diameter_tolerance_mm=.005,
                pin_diameter_tolerance_mm=.01)
    def size(reserve):
        return drawing.check_collision_fit(path,19.72,13.89,.08,**spec,mating_axis_pivot_x_mm=92,
            diameter_repair_step_mm=.001,diameter_pivot_tolerance_mm=1.35,diameter_repair_reserve_mm=reserve)["diameter_fit"]["shop_repair"]
    result = size(.005)
    baseline = size(None)
    assert baseline["interfaces"]==result["interfaces"]
    repairs = result["with_additional_reserve"]["interfaces"]
    for i,x in enumerate(result["pivot_endpoints_mm"]):
        direct = drawing.check_collision_fit(path,repairs["housing"]["diameter_mm"],repairs["pin"]["diameter_mm"],
                                            .085,**spec,mating_axis_pivot_x_mm=x)
        for side in repairs:
            repair = repairs[side]
            assert repair["endpoint_radial_margins_mm"][i]==pytest.approx(direct["remaining_radial_margin_mm"][side],abs=1e-16)
            assert repair["increments_above_baseline"]==repair["increments"]-baseline["interfaces"][side]["increments"]
    assert all(q["increments_above_baseline"]==0 for q in size(0)["with_additional_reserve"]["interfaces"].values())
    with pytest.raises(ValueError):
        size(-1)


def test_solid_pin_repair_bending_worst_diameter_and_scaling():
    d = drawing._solid_pin_bending(11,1,100,100,200)
    assert d["minimum_diameter_mm"]==10
    assert d["peak_bending_stress_mpa"]==pytest.approx(8*100*100/(math.pi*10**3))
    assert d["midspan_deflection_um"]==pytest.approx(1000*100*100**3/(48*200000*(math.pi*10**4/64)))
    twice = drawing._solid_pin_bending(21,1,100,100,200)
    assert twice["peak_bending_stress_mpa"]==pytest.approx(d["peak_bending_stress_mpa"]/8)
    assert twice["midspan_deflection_um"]==pytest.approx(d["midspan_deflection_um"]/16)
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    for invalid in ((-1,100,200),(1,0,200),(1,100,float("nan"))):
        with pytest.raises(ValueError):
            drawing.check_collision_fit(path,20,13,mating_axis_pivot_x_mm=100,housing_axis_tilt_deg=0,
                                       diameter_repair_step_mm=.001,pin_diameter_tolerance_mm=.01,pin_bending=invalid)
    fit = drawing.check_collision_fit(path,20,15,.08,mating_axis_pivot_x_mm=100,
        housing_axis_tilt_deg=0,diameter_repair_step_mm=.001,pin_diameter_tolerance_mm=.01,
        diameter_repair_reserve_mm=.005,pin_bending=(100,150,200))
    shop = fit["diameter_fit"]["shop_repair"]
    bend = shop["solid_pin_bending"]
    for key,study in (("baseline_repair",shop),("reserved_repair",shop["with_additional_reserve"])):
        diameter = study["interfaces"]["pin"]["diameter_mm"]
        assert bend[key] == drawing._solid_pin_bending(diameter,.01,100,150,200)
    assert bend["reserved_repair"]["midspan_deflection_um"] > bend["original"]["midspan_deflection_um"]


def test_pin_static_load_limits_with_zero_load_and_capacity_boundary():
    def check(load,limits):
        return drawing._solid_pin_bending(11,1,load,100,200,limits=limits)["static_load_screen"]
    for limits,governs in (((2,200),"stress"),((200,2),"deflection")):
        zero = check(0,limits)
        capacity = zero["allowable_load_n"]
        assert zero["passes"] and capacity>0 and zero["governing_constraints"]==[governs]
        assert capacity==min(zero["allowable_load_by_constraint_n"].values())
        assert check(capacity,limits)["passes"]
        assert not check(math.nextafter(capacity,math.inf),limits)["passes"]
    assert check(0,(0,0))["passes"] and check(0,(0,0))["governing_constraints"]==["stress","deflection"]
    assert not check(1,(0,0))["passes"]
    with pytest.raises(ValueError):
        drawing.check_collision_fit(None,20,13,pin_bending_limits=(10,-1))


def test_bending_limited_reserve_replays_both_pivots_and_neighboring_diameters():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    options = dict(housing_axis_tilt_deg=.0031,pin_axis_tilt_deg=.0031,
                   housing_diameter_tolerance_mm=.005,pin_diameter_tolerance_mm=.01)
    base = drawing.check_collision_fit(path,19.4,13.5,.08,mating_axis_pivot_x_mm=92,
        diameter_pivot_tolerance_mm=1.35,diameter_repair_step_mm=.001,
        pin_bending=(100,150,200),pin_bending_limits=(18,25),**options)
    shop = base["diameter_fit"]["shop_repair"]
    result = shop["solid_pin_bending"]["reserve_capacity"]
    assert result["feasible"] and result["pin"]["passes"] and not result["next_smaller_pin"]["passes"]
    bore = result["minimum_matching_bore"]["diameter_mm"]
    pin = result["pin"]["diameter_mm"]
    def margins(bore,pivot):
        return drawing.check_collision_fit(path,bore,pin,.08,mating_axis_pivot_x_mm=pivot,
                                           **options)["remaining_radial_margin_mm"]
    replays = [margins(bore,p) for p in shop["pivot_endpoints_mm"]]
    capacity = result["maximum_additional_reserve_mm"]
    assert min(r["pin"] for r in replays)==pytest.approx(capacity,abs=1e-14)
    assert min(r["housing"] for r in replays)>=capacity-1e-14
    assert min(margins(bore-.001,p)["housing"] for p in shop["pivot_endpoints_mm"])<capacity
    blocked = drawing.check_collision_fit(path,19.4,13.5,.08,mating_axis_pivot_x_mm=92,
        diameter_repair_step_mm=.001,pin_bending=(100,150,200),pin_bending_limits=(0,0),**options)
    assert blocked["diameter_fit"]["shop_repair"]["solid_pin_bending"]["reserve_capacity"]["status"]=="original_pin_fails_bending"


@pytest.mark.parametrize("limits,governs", [((15,19.33),"deflection"),((12,100),"stress")])
def test_pin_support_span_forward_boundary(limits,governs):
    def beam(span):
        return drawing._solid_pin_bending(13.878,.01,100,span,200,limits=limits)
    sizing = drawing._solid_pin_bending(13.878,.01,100,150,200,limits=limits,size_span=True)["support_span_sizing"]
    span = sizing["maximum_span_mm"]
    assert sizing["required_reduction_mm"]==150-span
    assert beam(span)["static_load_screen"]["passes"]
    assert sizing["next_span_mm"]==math.nextafter(span,math.inf)
    assert not beam(sizing["next_span_mm"])["static_load_screen"]["passes"]
    assert sizing["next_span_violations"]==[governs]
    if governs=="deflection":
        assert beam(149.9)["static_load_screen"]["passes"] and not beam(150)["static_load_screen"]["passes"]


def test_pin_support_span_zero_load_and_zero_allowables():
    def size(load,limits):
        return drawing._solid_pin_bending(13.878,.01,load,150,200,limits=limits,size_span=True)["support_span_sizing"]
    assert size(0,(0,0))["status"]=="unbounded_zero_load"
    for limits in ((0,10),(10,0),(0,0)):
        result = size(100,limits)
        assert result["status"]=="no_positive_span" and result["required_reduction_mm"] is None


def test_pin_support_span_drawing_checks_every_installed_endpoint():
    def beam(span,grid=None,load=100,limits=(15,19.33)):
        return drawing._solid_pin_bending(13.878,.01,load,span,200,limits=limits,
                                         size_span=grid is not None,span_drawing=grid)
    result = beam(150,(.1,.05))["support_span_sizing"]["drawing_grid"]
    assert result["selected"]["installed_span_mm"]==[149.75,149.85]
    assert result["next_step"]["installed_span_mm"]==[149.85,149.95]
    for choice in (result["selected"],result["next_step"]):
        actual = [beam(span)["static_load_screen"]["passes"] for span in choice["installed_span_mm"]]
        assert actual==[not failures for failures in choice["endpoint_violations"]]
    assert result["selected"]["passes"] and not result["next_step"]["passes"]
    blocked = beam(150,(100,100))["support_span_sizing"]["drawing_grid"]
    assert blocked["status"]=="no_passing_grid_span"
    assert blocked["first_positive_interval"]["installed_span_mm"]==[100,300]
    assert beam(150,(.1,.05),0,(0,0))["support_span_sizing"]["drawing_grid"]["status"]=="unbounded_zero_load"
    with pytest.raises(ValueError,match="Pin span drawing"):
        drawing.check_collision_fit(None,20,13,pin_span_drawing_mm=(0,-1))


def test_equal_pin_support_settlement_capacity_span_and_grid():
    def beam(span,k,limit=19.33):
        return drawing._solid_pin_bending(13.878,.01,100,span,200,limits=(15,limit),
                                          size_span=True,span_drawing=(.1,.05),support_stiffness_n_mm=k)
    rigid,elastic = beam(150,None),beam(150,100000)
    assert elastic["reaction_per_support_n"]==50
    assert elastic["support_settlement_um"]==.5
    assert elastic["beam_bending_um"]==rigid["midspan_deflection_um"]
    assert elastic["midspan_deflection_um"]==pytest.approx(rigid["midspan_deflection_um"]+.5)
    assert elastic["peak_bending_stress_mpa"]==rigid["peak_bending_stress_mpa"]
    assert elastic["static_load_screen"]["allowable_load_n"]==pytest.approx(100*19.33/elastic["midspan_deflection_um"])
    sizing = elastic["support_span_sizing"]
    assert beam(sizing["maximum_span_mm"],100000)["static_load_screen"]["passes"]
    assert not beam(sizing["next_span_mm"],100000)["static_load_screen"]["passes"]
    assert sizing["drawing_grid"]["selected"]["nominal_span_mm"]==148.5
    for limit in (.49,.5):
        blocked = beam(150,100000,limit)["support_span_sizing"]
        assert blocked["settlement_exhausts_displacement_limit"] and blocked["status"]=="no_positive_span"
        assert blocked["drawing_grid"]["status"]=="no_passing_grid_span"
    for value in (0,-1,float("inf")):
        with pytest.raises(ValueError,match="stiffness"):
            drawing.check_collision_fit(None,20,13,pin_bending=(100,150,200),pin_support_stiffness_n_mm=value)


def test_inverse_pin_support_sizing_replays_adjacent_stiffness_and_unattainable_cases():
    from fractions import Fraction
    def beam(load=100,limits=(15,19.33),stiffness=None):
        return drawing._solid_pin_bending(13.878,.01,load,Fraction("148.65"),200,
            limits=limits,size_support=True,support_stiffness_n_mm=stiffness)
    result = beam()["support_stiffness_sizing"]
    minimum = result["minimum_stiffness_per_end_n_mm"]
    assert minimum==pytest.approx(103112.48099048)
    assert beam(stiffness=minimum)["static_load_screen"]["passes"]
    assert not beam(stiffness=math.nextafter(minimum,0))["static_load_screen"]["passes"]
    assert result["next_lower_deflection_margin_um"]<0
    assert beam(load=0,limits=(0,0))["support_stiffness_sizing"]["status"]=="any_positive_stiffness_zero_load"
    assert beam(limits=(1,20))["support_stiffness_sizing"]["status"]=="stress_exceeds_limit"
    assert beam(limits=(15,1))["support_stiffness_sizing"]["status"]=="rigid_deflection_exceeds_limit"
    rigid = 100*Fraction("0.14865")**3*10**6/(48*200*10**9*
        (Fraction(math.pi)*((Fraction(13.878)-Fraction(.01))/1000)**4/64))
    assert beam(limits=(15,rigid))["support_stiffness_sizing"]["status"]=="rigid_support_only"
    with pytest.raises(ValueError,match="support sizing"):
        drawing.check_collision_fit(None,20,13,size_pin_support_at_mm=(1,1))


def test_unequal_pin_supports_swapping_and_symmetric_limit():
    def beam(k):
        return drawing._solid_pin_bending(13.878,.01,100,150,200,limits=(15,19.33),
                                          size_span=True,support_stiffness_n_mm=k)
    left,right = beam((100000,50000)),beam((50000,100000))
    assert left["reaction_per_support_n"]==50
    assert left["support_settlement_left_right_um"]==[.5,1]
    assert right["support_settlement_left_right_um"]==[1,.5]
    assert left["support_chord_rotation_rad"]==pytest.approx(math.atan(.0005/150))
    assert right["support_chord_rotation_rad"]==-left["support_chord_rotation_rad"]
    assert left["midspan_deflection_um"]==pytest.approx(left["beam_bending_um"]+.75)
    for key in ("midspan_deflection_um","peak_bending_stress_mpa","static_load_screen","support_span_sizing"):
        assert left[key]==right[key]
        assert beam(100000)[key]==beam((100000,100000))[key]
    assert beam((100000,100000))["support_chord_rotation_rad"]==0
    for invalid in ([],[1],[1,2,3],(1,-1),(math.inf,1)):
        with pytest.raises(ValueError,match="support stiffness"):
            drawing.check_collision_fit(None,20,13,pin_bending=(100,150,200),pin_support_stiffness_n_mm=invalid)


def test_pin_full_span_peak_midpoint_interior_and_support():
    def case(left,right,load=100):
        return drawing._solid_pin_bending(13.878,.01,load,150,200,limits=(15,20.1133),
                                          support_stiffness_n_mm=(left,right))
    def peak(row):
        return row["full_span_displacement"]
    row = case(100000,50000)
    site = peak(row)
    assert row["static_load_screen"]["passes"] and not site["meets_midpoint_limit_everywhere"]
    fraction = site["span_fraction"]
    assert .5<fraction<1
    # Independent reconstruction of the piecewise cubic from its midspan value.
    left,right = row["support_settlement_left_right_um"]
    beam = row["beam_bending_um"]
    def displacement(t):
        u = min(t,1-t)
        return (1-t)*left+t*right+beam*(3*u-4*u**3)
    expected = displacement(fraction)
    assert expected>max(displacement(fraction-.001),displacement(fraction+.001))
    assert site["maximum_displacement_m_upper_bound"]==pytest.approx(expected*1e-6,abs=1e-16)
    assert peak(case(50000,100000))["position_from_left_mm"]==pytest.approx(150-site["position_from_left_mm"])
    assert peak(case(100000,100000))["position_from_left_mm"]==75
    endpoint = peak(case(100,100000))
    assert endpoint["position_from_left_mm"]==0
    assert endpoint["maximum_displacement_m_upper_bound"]==pytest.approx(.0005)
    assert peak(case(100000,50000,0))["all_positions_tied"]


@pytest.mark.parametrize("limits,expected", [((15,20.1133),"full_span_deflection"),((10,30),"stress")])
def test_pin_full_span_load_limit_forward_replay(limits,expected):
    def beam(load,limits=limits):
        return drawing._solid_pin_bending(13.878,.01,load,150,200,limits=limits,
                                          support_stiffness_n_mm=(100000,50000))
    screen = beam(0)["full_span_load_screen"]
    safe,next_load = screen["allowable_load_n"],screen["next_load_n"]
    assert next_load==math.nextafter(safe,math.inf)
    assert screen["next_load_violations"]==[expected]
    for force,passes in ((safe,True),(next_load,False)):
        row = beam(force)
        forward = row["full_span_displacement"]["meets_midpoint_limit_everywhere"]
        assert (forward and row["static_load_screen"]["stress_margin_mpa"]>=0)==passes
        assert row["full_span_load_screen"]["passes"]==passes
    zero = beam(0,(0,0))["full_span_load_screen"]
    assert zero["allowable_load_n"]==0 and zero["passes"]
    assert zero["next_load_violations"]==["stress","full_span_deflection"]


def test_full_span_grid_replays_selected_and_next_nominal_endpoints():
    from fractions import Fraction
    def beam(span,load=100,limits=(15,20.133),size=False):
        return drawing._solid_pin_bending(13.878,.01,load,span,200,limits=limits,size_span=size,
                                          span_drawing=(.1,.05),support_stiffness_n_mm=(100000,50000))
    sizing = beam(150,size=True)["support_span_sizing"]
    grid = sizing["full_span_drawing_grid"]
    assert sizing["drawing_grid"]["selected"]["nominal_span_mm"]==150
    assert grid["selected"]["nominal_span_mm"]==149.9
    for row in (grid["selected"],grid["next_step"]):
        endpoints = [beam(Fraction(str(x))) for x in row["installed_span_mm"]]
        assert [r["full_span_load_screen"]["violations"] for r in endpoints]==row["endpoint_violations"]
    assert grid["next_step"]["endpoint_violations"]==[[],["full_span_deflection"]]
    assert beam(150,load=0,size=True)["support_span_sizing"]["full_span_drawing_grid"]["status"]=="unbounded_zero_load"
    blocked = beam(150,limits=(15,.9),size=True)["support_span_sizing"]["full_span_drawing_grid"]
    assert blocked["status"]=="no_passing_grid_span"


def test_full_span_reserve_selects_next_thicker_pin_and_replays_endpoints():
    from fractions import Fraction as F
    # Known initial signed radial gaps at two pivot endpoints in millimeters.
    residuals = {"pin":[F("-.0008"),F("-.0006")],"housing":[F("-.001"),F("-.0005")]}
    args = (13.89,19.72,F(.01),F(.005),F(".001"),residuals,F(1),(100,150,200),(15,20.1133),(100000,50000))
    mid = drawing._bending_limited_reserve(*args)
    full = drawing._bending_limited_reserve(*args,full_span=True)
    assert mid["pin"]["diameter_mm"]==13.878 and full["pin"]["diameter_mm"]==13.879
    assert full["next_smaller_pin"]["diameter_mm"]==mid["pin"]["diameter_mm"]
    assert not full["next_smaller_pin"]["passes"] and full["pin"]["passes"]
    for pin,passes in ((13.878,False),(13.879,True)):
        replay = drawing._solid_pin_bending(pin,.01,100,150,200,limits=(15,20.1133),support_stiffness_n_mm=args[-1])
        assert replay["static_load_screen"]["passes"]
        assert replay["full_span_displacement"]["meets_midpoint_limit_everywhere"]==passes
    reserve = F(full["maximum_additional_reserve_exact_mm"])
    assert reserve==min(residuals["pin"])+(F(13.89)-F(13.879))/2
    bore = full["minimum_matching_bore"]
    assert min(bore["endpoint_radial_margins_mm"])>=0 and min(bore["previous_endpoint_radial_margins_mm"])<0


def test_installed_span_reserve_replays_upper_and_lower_stock_boundary():
    from fractions import Fraction as F
    gaps = {"pin":[F("-.0008"),F("-.0006")],"housing":[F("-.001"),F("-.0005")]}
    args = (13.89,19.72,F(.01),F(.005),F(".001"),gaps,F(1),(100,150,200),(15,20.1133),(100000,50000))
    result = drawing._installed_span_reserve(*args,.05)
    assert result["installed_span_mm"]==[149.95,150.05]
    assert result["pin"]["diameter_mm"]==13.882
    assert result["next_smaller_pin"]["diameter_mm"]==13.881
    for name,statuses in (("pin",[True,True]),("next_smaller_pin",[True,False])):
        rows = result["endpoint_replay"][name]["endpoints"]
        assert [r["passes"] for r in rows]==statuses
        for row in rows:
            check = drawing._solid_pin_bending(result[name]["diameter_mm"],.01,100,F(str(row["span_mm"])),200,
                                               limits=args[-2],support_stiffness_n_mm=args[-1])
            assert check["full_span_displacement"]==row["peak"]
    fixed = drawing._bending_limited_reserve(*args,full_span=True)
    assert drawing._installed_span_reserve(*args,0)["maximum_additional_reserve_mm"]==fixed["maximum_additional_reserve_mm"]
    assert drawing._installed_span_reserve(*args,150)["status"]=="nonpositive_installed_span"


def test_requested_reserve_design_integrates_shop_pivot_and_installed_spacing():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    def screen(limits,reserve=.005,load=100):
        report = drawing.check_collision_fit(path,19.72,13.89,.08,mating_axis_pivot_x_mm=92,
            housing_axis_tilt_deg=.0031,pin_axis_tilt_deg=.0031,diameter_pivot_tolerance_mm=1.35,
            housing_diameter_tolerance_mm=.005,pin_diameter_tolerance_mm=.01,diameter_repair_step_mm=.001,
            diameter_repair_reserve_mm=reserve,pin_bending=(load,150,200),pin_bending_limits=limits,
            pin_span_drawing_mm=(.1,.05),pin_support_stiffness_n_mm=(100000,50000))
        return report["diameter_fit"]["shop_repair"]["solid_pin_bending"]["requested_reserve_design"]
    design = screen((15,20.1133))
    assert design["feasible"] and not design["rejection_reasons"]
    assert all(row["passes"] for row in design["spacing_replay"])
    from fractions import Fraction
    capacity = design["installed_static_load_capacity"]
    safe = capacity["allowable_load_n"]
    assert safe==min(row["load_screen"]["allowable_load_n"] for row in design["spacing_replay"])
    assert capacity["remaining_load_n"]==safe-100
    assert capacity["next_load_n"]==math.nextafter(safe,math.inf)
    for applied,expected in ((safe,True),(capacity["next_load_n"],False)):
        violations = []
        for row in design["spacing_replay"]:
            beam = drawing._solid_pin_bending(design["nominal_pin_mm"],.01,applied,
                Fraction(str(row["installed_span_mm"])),200,limits=(15,20.1133),support_stiffness_n_mm=(100000,50000))
            failures = []
            if beam["static_load_screen"]["stress_margin_mpa"]<0:
                failures.append("stress")
            if not beam["full_span_displacement"]["meets_midpoint_limit_everywhere"]:
                failures.append("full_span_deflection")
            if failures:
                violations.append(dict(end=row["end"],installed_span_mm=row["installed_span_mm"],next_load_violations=failures))
        assert (not violations)==expected
        if violations:
            assert violations==capacity["governing_endpoints"]
    for row in design["pivot_replay"]:
        fit = drawing.check_collision_fit(path,design["nominal_housing_bore_mm"],design["nominal_pin_mm"],.085,
            mating_axis_pivot_x_mm=row["pivot_x_mm"],housing_axis_tilt_deg=.0031,pin_axis_tilt_deg=.0031,
            housing_diameter_tolerance_mm=.005,pin_diameter_tolerance_mm=.01)
        assert fit["passes"]
        assert fit["remaining_radial_margin_mm"]==pytest.approx(row["remaining_radial_margin_mm"],abs=1e-13)
    assert screen((15,.9))["rejection_reasons"]==["full_span_deflection"]
    assert screen((15,20),reserve=20)["rejection_reasons"]==["pin_diameter_grid_infeasible"]
    unloaded = screen((0,0),load=0)
    assert unloaded["feasible"] and unloaded["nominal_support_span_mm"]==150


def test_integrated_extra_registration_budget_rounds_inward_and_replays():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    # Binary-exact clearance/reserve sum and pivot endpoints allow direct boundary replay.
    clearance,reserve = .0625,.015625
    kwargs = dict(housing_axis_tilt_deg=.0031,pin_axis_tilt_deg=.0031,
                  housing_diameter_tolerance_mm=.005,pin_diameter_tolerance_mm=.01)
    base = drawing.check_collision_fit(path,19.72,13.89,clearance,mating_axis_pivot_x_mm=92,
        diameter_pivot_tolerance_mm=1.25,housing_axis_offset_mm=.004,pin_axis_offset_mm=.003,
        diameter_repair_step_mm=.001,diameter_repair_reserve_mm=reserve,pin_bending=(100,150,200),
        pin_bending_limits=(15,20.1133),pin_span_drawing_mm=(.1,.05),pin_support_stiffness_n_mm=(100000,50000),**kwargs)
    design = base["diameter_fit"]["shop_repair"]["solid_pin_bending"]["requested_reserve_design"]
    budget = design["additional_registration_budget"]
    values = {s:b["additional_mm"] for s,b in budget["interfaces"].items()}
    assert budget["common_additional_mm"]==min(values.values())
    assert budget["limiting_interfaces"]==[s for s,m in values.items() if m==min(values.values())]
    for side,interface in budget["interfaces"].items():
        for exceed in (False,True):
            offsets = {"housing_axis_offset_mm":.004,"pin_axis_offset_mm":.003}
            bound = interface["maximum_total_offset_mm"]
            offsets[side+"_axis_offset_mm"] = math.nextafter(bound,math.inf) if exceed else bound
            replay = drawing.check_collision_fit(path,design["nominal_housing_bore_mm"],design["nominal_pin_mm"],
                clearance+reserve,mating_axis_pivot_x_mm=interface["limiting_pivots_mm"][0],**kwargs,**offsets)
            assert replay["passes"]== (not exceed)


def test_requested_force_margin_reselects_spacing_and_replays_at_target():
    from fractions import Fraction
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/transfer-shaft-collision.urdf"
    def select(extra):
        report = drawing.check_collision_fit(path,19.72,13.89,.08,mating_axis_pivot_x_mm=92,
            housing_axis_tilt_deg=.0031,pin_axis_tilt_deg=.0031,diameter_pivot_tolerance_mm=1.35,
            housing_diameter_tolerance_mm=.005,pin_diameter_tolerance_mm=.01,diameter_repair_step_mm=.001,
            diameter_repair_reserve_mm=.005,pin_bending=(100,150,200),pin_bending_limits=(15,20.1133),
            pin_span_drawing_mm=(.1,.05),pin_support_stiffness_n_mm=(100000,50000),pin_load_reserve_n=extra)
        return report["diameter_fit"]["shop_repair"]["solid_pin_bending"]
    result = select(1)
    base,design = result["requested_reserve_design"],result["load_reserved_design"]
    assert design["feasible"] and design["nominal_support_span_mm"]<base["nominal_support_span_mm"]
    assert design["nominal_pin_mm"]==base["nominal_pin_mm"]
    for row in design["spacing_replay"]:
        for applied in (100,101):
            forward = drawing._solid_pin_bending(design["nominal_pin_mm"],.01,applied,Fraction(str(row["installed_span_mm"])),
                200,limits=(15,20.1133),support_stiffness_n_mm=(100000,50000))
            assert forward["full_span_load_screen"]["passes"]
    assert design["installed_static_load_capacity"]["remaining_load_n"]>=1
    assert not design["next_spacing_at_qualification_load"]["passes"]
    supports = result["load_reserved_support_design"]
    assert supports["feasible"] and supports["nominal_span_mm"]==base["nominal_support_span_mm"]
    assert supports["qualification_load_n"]==101
    minimum = supports["minimum_stiffness_per_end_n_mm"]
    for span in supports["installed_span_mm"]:
        replay = drawing._solid_pin_bending(base["nominal_pin_mm"],.01,101,Fraction(str(span)),200,
            limits=(15,20.1133),support_stiffness_n_mm=(minimum,minimum))
        assert replay["full_span_load_screen"]["passes"]
    weaker = math.nextafter(minimum,0.)
    replay = drawing._solid_pin_bending(base["nominal_pin_mm"],.01,101,Fraction(str(max(supports["installed_span_mm"]))),
        200,limits=(15,20.1133),support_stiffness_n_mm=(weaker,weaker))
    assert not replay["full_span_load_screen"]["passes"]
    assert not select(10000)["load_reserved_support_design"]["feasible"]
    assert select(0)["load_reserved_design"]["nominal_support_span_mm"]==base["nominal_support_span_mm"]
    assert not select(10000)["load_reserved_design"]["feasible"]
    with pytest.raises(ValueError,match="Pin load reserve"):
        select(-1)


def test_installed_right_support_replacement_retains_left_and_replays_boundary():
    from fractions import Fraction as F
    args = (13.876,.01,101,200,(15,20.1133),F("149.9"),F(".05"))
    right = drawing._installed_right_support_sizing(*args,(100000,50000))
    k = right["minimum_right_stiffness_n_mm"]
    assert right["feasible"] and k==pytest.approx(80876.29042499)
    assert all(row["passes"] for row in right["endpoint_replay"])
    assert right["next_lower_stiffness_n_mm"]==math.nextafter(k,0.)
    weak = drawing._solid_pin_bending(args[0],args[1],args[2],F("149.95"),args[3],limits=args[4],
                                      support_stiffness_n_mm=(100000,right["next_lower_stiffness_n_mm"]))
    assert not weak["full_span_load_screen"]["passes"]
    assert drawing._installed_right_support_sizing(*args,(1,50000))["status"]=="infeasible_with_rigid_right_support"
    zero = drawing._installed_right_support_sizing(13.876,.01,0,200,(0,0),F("149.9"),F(".05"),(1,50000))
    assert zero["feasible"] and zero["minimum_right_stiffness_n_mm"] is None


def test_right_support_supplier_tolerance_and_adjacent_nominal_rating():
    from fractions import Fraction as F
    args = (13.876,.01,101,200,(15,20.1133),F("149.9"),F(".05"),(100000,50000))
    design = drawing._installed_right_support_sizing(*args,shortfall=.05)
    supplier = design["supplier_rating"]
    k = supplier["minimum_nominal_n_mm"]
    assert supplier["feasible"] and k==pytest.approx(85132.93728946404)
    assert F(supplier["lower_stiffness_exact_n_mm"])==F(k)*F(".95")
    for candidate,expected in ((k,True),(math.nextafter(k,0.),False)):
        score = drawing._solid_pin_bending(13.876,.01,101,F("149.95"),200,limits=args[4],
            support_stiffness_n_mm=(100000,F(candidate)*F(".95")))
        assert score["full_span_load_screen"]["passes"]==expected
    assert drawing._installed_right_support_sizing(*args,shortfall=0)["supplier_rating"]["minimum_nominal_n_mm"]==design["minimum_right_stiffness_n_mm"]
    for invalid in (-.01,1,float("nan")):
        with pytest.raises(ValueError,match="shortfall"):
            drawing.check_collision_fit(None,20,13,pin_load_reserve_n=1,pin_right_support_shortfall=invalid)


def test_right_support_catalog_screens_weakest_stock_at_both_span_limits():
    from fractions import Fraction as F
    args = (13.876,.01,101,200,(15,20.1133),F("149.9"),F(".05"),(100000,50000))
    catalog = drawing._installed_right_support_sizing(*args,shortfall=.05,catalog=[90000,85000,86000])["catalog"]
    assert catalog["lowest_passing_nominal_n_mm"]==86000
    assert [row["passes"] for row in catalog["candidates"]]==[False,True,True]
    for row in catalog["candidates"]:
        effective = F(row["nominal_n_mm"])*F(".95")
        loads = [drawing._solid_pin_bending(13.876,.01,101,end,200,limits=args[4],support_stiffness_n_mm=(100000,effective))
                 ["full_span_load_screen"]["allowable_load_n"] for end in (F("149.85"),F("149.95"))]
        assert row["allowable_load_n"]==min(loads)
        assert row["headroom_at_qualification_n"]==min(loads)-101
    assert drawing._installed_right_support_sizing(*args,shortfall=.05,catalog=[85000])["catalog"]["lowest_passing_nominal_n_mm"] is None
    for invalid in ([],[0],[1,1],[math.nan],[-1]):
        with pytest.raises(ValueError,match="catalog"):
            drawing.check_collision_fit(None,20,13,pin_load_reserve_n=1,pin_right_support_catalog=invalid)


def test_catalog_with_two_support_shortfalls_replays_combined_extremes():
    from fractions import Fraction as F
    args = (13.876,.01,101,200,(15,20.1133),F("149.9"),F(".05"),(100000,50000))
    options = dict(shortfall=.05,catalog=[85000,86000,90000])
    fixed = drawing._installed_right_support_sizing(*args,**options)["catalog"]
    both = drawing._installed_right_support_sizing(*args,**options,left_shortfall=.05)["catalog"]
    assert fixed["lowest_passing_nominal_n_mm"]==86000
    assert both["retained_left_guaranteed_n_mm"]==95000 and both["lowest_passing_nominal_n_mm"]==90000
    for candidate in both["candidates"]:
        effective = F(candidate["nominal_n_mm"])*F(".95")
        for row in candidate["endpoint_replay"]:
            expected = drawing._solid_pin_bending(13.876,.01,101,F(str(row["installed_span_mm"])),200,
                limits=args[4],support_stiffness_n_mm=(95000,effective))
            assert expected["full_span_load_screen"]==row["load_screen"]
    for invalid in (-.05,1,float("inf")):
        with pytest.raises(ValueError,match="Left support shortfall"):
            drawing.check_collision_fit(None,20,13,pin_right_support_catalog=[90000],pin_left_support_shortfall=invalid)


def test_catalog_inverse_left_shortfall_replays_last_passing_float_and_neighbor():
    from fractions import Fraction as F
    supports = (100000,50000)
    ends = (F("149.85"),F("149.95"))
    args = (13.876,.01,101,200,(15,20.1133),F("149.9"),F(".05"),supports)
    rows = drawing._installed_right_support_sizing(*args,shortfall=.05,catalog=[85000,86000,90000])["catalog"]["candidates"]
    assert rows[0]["left_shortfall_budget"]["status"]=="fails_at_nominal_left"
    for row,expected in zip(rows[1:],(.01233610435,.06276072774)):
        budget = row["left_shortfall_budget"]
        maximum = budget["maximum_fraction"]
        assert maximum==pytest.approx(expected)
        assert budget["next_fraction"]==math.nextafter(maximum,1.)
        for trial,passed in ((maximum,True),(budget["next_fraction"],False)):
            pair = (F(supports[0])*(1-F(str(trial))),F(row["nominal_n_mm"])*F(".95"))
            forwards = [drawing._solid_pin_bending(13.876,.01,101,end,200,limits=args[4],
                        support_stiffness_n_mm=pair)["full_span_load_screen"]["passes"] for end in ends]
            assert all(forwards)==passed and forwards[0]


def test_offset_pin_center_mirror_end_load_and_invalid_positions():
    from fractions import Fraction as F
    span = F("149.95")
    pair = (95000,85500)
    def study(offset,supports=pair):
        return drawing._offset_pin_screen(13.876,.01,101,200,(15,20.1133),span,offset,supports)
    center = study(0)
    reference = drawing._solid_pin_bending(13.876,.01,101,span,200,limits=(15,20.1133),support_stiffness_n_mm=pair)
    assert center["peak_stress_mpa"]==reference["peak_bending_stress_mpa"]
    assert center["peak_displacement_um"]==pytest.approx(reference["full_span_displacement"]["maximum_displacement_m_upper_bound"]*1e6)
    left,right = study(-10),study(10,pair[::-1])
    assert left["peak_displacement_um"]==pytest.approx(right["peak_displacement_um"])
    assert left["peak_position_from_left_mm"]+right["peak_position_from_left_mm"]==pytest.approx(float(span))
    assert left["reactions_left_right_n"]==right["reactions_left_right_n"][::-1]
    end = study(float(span)/2)
    assert end["peak_stress_mpa"]==0 and end["peak_displacement_um"]==pytest.approx(101000/pair[1])
    with pytest.raises(ValueError,match="outside"):
        study(75)
    with pytest.raises(ValueError,match="offsets"):
        drawing.check_collision_fit(None,20,13,pin_right_support_catalog=[90000],pin_load_offsets_mm=[1,1])


def test_pin_load_position_search_bounds_unsampled_peak_and_observes_violation():
    from fractions import Fraction as F
    args = (13.876,.01,101,200)
    span,supports = F("149.95"),(95000,85500)
    def search(limit):
        return drawing._pin_load_position_search(*args,(15,limit),span,10,supports)
    result = search(20.1133)
    assert result["status"]=="bounded_pass"
    assert 0<result["estimated_critical_offset_mm"]<.1
    samples = [drawing._offset_pin_screen(*args,(15,20.1133),span,x,supports)["peak_displacement_um"] for x in (-10,0,10)]
    assert max(samples)<result["witness"]["peak_displacement_um"]
    assert search(20.10969)["status"]=="witnessed_violation"
    assert search(20.10971)["status"]=="inconclusive"
    with pytest.raises(ValueError,match="outside"):
        drawing._pin_load_position_search(*args,(15,20),span,75,supports)


def test_adaptive_load_search_resolves_only_ambiguous_cells_within_budget():
    from fractions import Fraction as F
    def study(limit,budget):
        return drawing._pin_load_position_search(13.876,.01,101,200,(15,limit),F("149.95"),10,
                                                 (95000,85500),refine_budget=budget)
    exhausted = study(20.10971,1)
    assert exhausted["status"]=="inconclusive" and exhausted["bisections_used"]==1
    assert exhausted["unresolved_intervals"]>0
    resolved = study(20.10971,32)
    assert resolved["status"]=="bounded_pass" and resolved["unresolved_intervals"]==0
    assert 1<resolved["bisections_used"]<32
    assert study(20.1133,32)["bisections_used"]==0
    assert study(20.10969,32)["status"]=="witnessed_violation"
    with pytest.raises(ValueError,match="refinements"):
        drawing.check_collision_fit(None,20,13,pin_load_refinements=-1)


def test_position_range_catalog_preserves_unresolved_lower_grade():
    from fractions import Fraction as F
    def select(grades,budget):
        result = drawing._installed_right_support_sizing(13.876,.01,101,200,(15,20.10971),F("149.9"),F(".05"),
            (100000,50000),shortfall=.05,catalog=grades,left_shortfall=.05,search_range=10,refine_budget=budget)
        return result["catalog"]["load_range_selection"]
    grades = [95000,85000,90000]
    limited = select(grades,1)
    assert limited["status"]=="lower_grades_unresolved" and limited["lowest_verified_nominal_n_mm"]==95000
    assert limited["unresolved_below_selected_n_mm"]==[90000] and limited["witnessed_failures_n_mm"]==[85000]
    proven = select(grades,32)
    assert proven["status"]=="lowest_verified" and proven["lowest_verified_nominal_n_mm"]==90000
    assert proven["verified_n_mm"]==[90000,95000] and not proven["unresolved_n_mm"]
    assert select([85000],32)["status"]=="all_grades_failed"
    assert select([85000,90000],1)["status"]=="inconclusive"


def test_catalog_shared_refinement_spends_only_to_resolve_lower_candidates():
    from fractions import Fraction as F
    def select(total,per_end=0):
        study = drawing._installed_right_support_sizing(13.876,.01,101,200,(15,20.10971),F("149.9"),F(".05"),
            (100000,50000),shortfall=.05,catalog=[95000,85000,90000],left_shortfall=.05,search_range=10,
            refine_budget=per_end,shared_budget=total)
        return study["catalog"]["load_range_selection"]
    for total,used,grade in ((0,0,95000),(1,1,95000),(5,4,90000)):
        result = select(total)
        summary = result["shared_refinement"]
        assert result["lowest_verified_nominal_n_mm"]==grade
        assert summary["used"]==used and summary["remaining"]==total-used
        assert sum(row["bisections"] for row in summary["allocations"])==used
        assert all(row["nominal_n_mm"]==90000 for row in summary["allocations"])
        assert result["unresolved_below_selected_n_mm"]==([90000] if grade==95000 else [])
    assert select(5,1)["shared_refinement"]["used"]==1
    with pytest.raises(ValueError,match="Shared refinements"):
        drawing.check_collision_fit(None,20,13,pin_shared_refinements=-1)


def test_catalog_continuous_displacement_margin_includes_interpolation_error():
    from fractions import Fraction as F
    args = (13.876,.01,101,200,(15,20.10971),F("149.9"),F(".05"),(100000,50000))
    def grades(budget):
        report = drawing._installed_right_support_sizing(*args,shortfall=.05,catalog=[85000,90000,95000],
            left_shortfall=.05,search_range=10,shared_budget=budget)
        return report["catalog"]["candidates"]
    failed,selected,higher = grades(5)
    margin = selected["certified_range_displacement_margin"]
    assert failed["certified_range_displacement_margin"] is None
    assert grades(1)[1]["certified_range_displacement_margin"] is None
    assert margin["interval_mm"]==[0,.078125] and margin["installed_span_mm"]==149.95
    assert 0<margin["lower_bound_um"]<higher["certified_range_displacement_margin"]["lower_bound_um"]
    first,last = map(lambda x:F(str(x)),margin["interval_mm"])
    for i in range(17):
        offset = first+(last-first)*i/16
        row = drawing._offset_pin_screen(*args[:5],F("149.95"),offset,(95000,85500),bound=True)
        assert F(margin["lower_bound_um"])<=F(20.10971)-row["upper_um"]


def test_requested_displacement_margin_changes_verified_grade_and_rounds_inward():
    from fractions import Fraction as F
    args = (13.876,.01,101,200,(15,20.10971),F("149.9"),F(".05"),(100000,50000))
    kwargs = dict(shortfall=.05,catalog=[85000,90000,95000],left_shortfall=.05,search_range=10,shared_budget=5)
    plain = drawing._installed_right_support_sizing(*args,**kwargs)["catalog"]
    screened = drawing._installed_right_support_sizing(*args,**kwargs,range_margin_um=.01)["catalog"]
    assert plain["load_range_selection"]["lowest_verified_nominal_n_mm"]==90000
    selected = screened["load_range_selection"]
    assert selected["lowest_verified_nominal_n_mm"]==95000
    assert selected["witnessed_failures_n_mm"]==[85000,90000]
    limit = selected["displacement_requirement"]
    exact = F(limit["original_limit_um"])-F(limit["required_margin_um"])
    assert F(limit["adjusted_limit_um"])<=exact==F(limit["adjusted_limit_exact_um"])
    bounds = screened["candidates"][-1]["certified_range_displacement_margin"]
    assert F(bounds["lower_bound_um"])<=F(bounds["above_requested_margin_um"])+F(.01)
    assert bounds["lower_bound_um"]>=.01
    with pytest.raises(ValueError,match="range margin"):
        drawing._installed_right_support_sizing(*args,**kwargs,range_margin_um=21)


def test_continuous_load_capacity_bounds_replay_lower_and_violate_above_upper():
    from fractions import Fraction as F
    end,pin,supports = F("149.95"),13.876,(95000,90250)
    for limits,criterion in (((15,F(20.10971)-F(.01)),"displacement"),((1,100),"stress")):
        result = drawing._pin_load_position_search(pin,.01,101,200,limits,end,10,supports)
        bound = result["capacity_bounds"]
        assert bound["safe_load_n"]<=bound["upper_load_n"] and bound["upper_constraint"]==criterion
        for position in (-10,-5,0,bound["upper_witness_offset_mm"],5,10):
            assert drawing._offset_pin_screen(pin,.01,bound["safe_load_n"],200,limits,end,position,supports)["passes"]
        above = math.nextafter(bound["upper_load_n"],math.inf)
        assert not drawing._offset_pin_screen(pin,.01,above,200,limits,end,bound["upper_witness_offset_mm"],supports)["passes"]
    zero = drawing._pin_load_position_search(pin,.01,0,200,(15,20),end,10,supports)
    assert zero["capacity_bounds"]["safe_load_n"]>0


def test_active_leaves_tighten_capacity_before_binary_pass_verdict():
    from fractions import Fraction as F
    args = (13.876,.01,101,200,(15,20.10971),F("149.95"),10,(95000,85500))
    reports = [drawing._pin_load_position_search(*args,refine_budget=n) for n in range(5)]
    bounds = [row["capacity_bounds"] for row in reports]
    for coarse,fine in zip(bounds,bounds[1:]):
        assert coarse["safe_load_n"]<=fine["safe_load_n"]<=fine["upper_load_n"]<=coarse["upper_load_n"]
    assert bounds[0]["safe_load_n"]<bounds[2]["safe_load_n"]<101<bounds[2]["upper_load_n"]
    assert reports[2]["status"]=="inconclusive"
    assert reports[4]["status"]=="bounded_pass" and bounds[4]["safe_load_n"]>=101
    end,_,springs = args[-3:]
    for bound in bounds:
        for offset in (-10,-.08,0,.05,.12,10):
            assert drawing._offset_pin_screen(args[0],args[1],bound["safe_load_n"],args[3],args[4],end,offset,springs)["passes"]
        above = math.nextafter(bound["upper_load_n"],math.inf)
        assert not drawing._offset_pin_screen(args[0],args[1],above,args[3],args[4],end,bound["upper_witness_offset_mm"],springs)["passes"]


def test_capacity_width_target_spends_only_available_bisections_after_pass():
    from fractions import Fraction as F
    args = (13.876,.01,101,200,(15,F(20.10971)-F(.01)),F("149.95"),10,(95000,90250))
    reports = [drawing._pin_load_position_search(*args,refine_budget=n,width_target=1e-5) for n in (0,1,32)]
    assert all(row["status"]=="bounded_pass" for row in reports)
    assert [row["capacity_bounds"]["width_status"] for row in reports]==["unresolved","unresolved","achieved"]
    assert [row["bisections_used"] for row in reports]==[0,1,6]
    final = reports[-1]["capacity_bounds"]
    assert F(final["upper_load_n"])-F(final["safe_load_n"])<=F(final["achieved_width_n"])<=F(1e-5)
    assert reports[0]["capacity_bounds"]["safe_load_n"]<=final["safe_load_n"]
    assert final["upper_load_n"]<=reports[0]["capacity_bounds"]["upper_load_n"]
    with pytest.raises(ValueError,match="capacity width"):
        drawing.check_collision_fit(None,20,13,pin_capacity_width_n=0)


def test_shared_qualification_precedes_selected_grade_precision():
    from fractions import Fraction as F
    def run(budget):
        return drawing._installed_right_support_sizing(13.876,.01,101,200,(15,20.10971),F("149.9"),F(".05"),
            (100000,50000),shortfall=.05,catalog=[85000,90000,95000],left_shortfall=.05,search_range=10,
            shared_budget=budget,width_target=.00001)["catalog"]
    for budget,width in ((4,"unresolved"),(8,"achieved")):
        result = run(budget)
        decision = result["load_range_selection"]
        assert decision["lowest_verified_nominal_n_mm"]==90000
        allocation = decision["shared_refinement"]
        first,*later = allocation["allocations"]
        assert first==dict(nominal_n_mm=90000,installed_span_mm=149.95,bisections=4,purpose="qualification")
        assert all(row["nominal_n_mm"]==90000 and row["purpose"]=="capacity_precision" for row in later)
        assert allocation["used"]==sum(end["bisections_used"] for grade in result["candidates"] for end in grade["load_position_search"])
        assert result["candidates"][1]["range_capacity_bounds"]["width_status"]==width
        assert allocation["remaining"]==(0 if budget==4 else 2)


def test_pin_overload_screen_exact_product_and_three_way_limits():
    from fractions import Fraction as F
    bounds = dict(safe_load_n=100.,upper_load_n=125.)
    assert drawing._overload_screen(100,1,bounds)["status"]=="verified"
    assert drawing._overload_screen(100,1.25,bounds)["status"]=="unresolved"
    assert drawing._overload_screen(100,1.25001,bounds)["status"]=="failed"
    # This exact product lies above its nearest binary64 value.
    rounded = float(F(101)*F("1.00028"))
    assert F(rounded)<F(101)*F("1.00028")
    report = drawing._overload_screen(101,1.00028,dict(safe_load_n=rounded,upper_load_n=rounded))
    assert report["status"]=="failed" and report["required_load_rounded_up_n"]==math.nextafter(rounded,math.inf)
    assert F(report["required_load_exact_n"])==F(101)*F("1.00028")
    for invalid in (.99,float("nan"),True):
        with pytest.raises(ValueError,match="overload factor"):
            drawing.check_collision_fit(None,20,13,pin_overload_factor=invalid)


def test_shared_overload_refinement_resolves_ambiguous_demand_within_budget():
    from fractions import Fraction as F
    def run(total,cap=0):
        return drawing._installed_right_support_sizing(13.876,.01,101,200,(15,20.10971),F("149.9"),F(".05"),
            (100000,50000),shortfall=.05,catalog=[85000,90000,95000],left_shortfall=.05,search_range=10,
            range_margin_um=.01,overload_factor=1.000275,shared_budget=total,refine_budget=cap)["catalog"]
    for budget,cap,verified,spent in ((0,0,False,0),(1,0,False,1),(4,1,False,1),(4,0,True,2)):
        cat = run(budget,cap)
        assert cat["overload_selection"]["verified"]==([95000] if verified else [])
        assert cat["overload_selection"]["unresolved"]==([] if verified else [95000])
        summary = cat["load_range_selection"]["shared_refinement"]
        assert summary["used"]==spent and summary["remaining"]==budget-spent
        assert all(row["purpose"]=="overload_refinement" and row["nominal_n_mm"]==95000 for row in summary["allocations"])
        bounds = cat["candidates"][-1]["range_capacity_bounds"]
        assert (F(bounds["safe_load_n"])>=F("101.027775"))==verified


def test_shared_overload_plus_width_prioritizes_grade_selection_then_precision():
    from fractions import Fraction as F
    def run(budget):
        return drawing._installed_right_support_sizing(13.876,.01,101,200,(15,20.10971),F("149.9"),F(".05"),
            (100000,50000),shortfall=.05,catalog=[94000,95000,96000],left_shortfall=.05,search_range=10,
            range_margin_um=.01,overload_factor=1.000275,shared_budget=budget,width_target=.00001)["catalog"]
    for budget,precision in ((2,0),(4,2),(8,4)):
        cat = run(budget)
        failed,chosen,_ = cat["candidates"]
        assert failed["nominal_n_mm"]==94000 and all(x["status"]=="bounded_pass" for x in failed["load_position_search"])
        assert failed["overload_screen"]["status"]=="failed"
        assert cat["overload_selection"]["lowest_verified_nominal_n_mm"]==95000
        summary = cat["load_range_selection"]["shared_refinement"]
        expected = [(95000,"overload_refinement",2)]
        if precision:
            expected.append((95000,"capacity_precision",precision))
        assert [(r["nominal_n_mm"],r["purpose"],r["bisections"]) for r in summary["allocations"]]==expected
        assert summary["remaining"]==budget-2-precision
        assert (chosen["range_capacity_bounds"]["width_status"]=="achieved")== (budget==8)


def test_unsorted_catalog_replacements_use_verified_overload_only():
    from fractions import Fraction as F

    def run(grades, budget):
        return drawing._installed_right_support_sizing(13.876,.01,101,200,(15,20.10971),
            F("149.9"),F(".05"),(100000,50000),shortfall=.05,catalog=grades,left_shortfall=.05,
            search_range=10,range_margin_um=.01,overload_factor=1.000275,
            shared_budget=budget,width_target=.00001)["catalog"]

    shuffled = run([96000,94000,95000], 0)
    assert shuffled == run([94000,95000,96000], 0)
    def recommendation(cat):
        return cat["overload_selection"]["replacements_for_failed_grades"][0]
    comparison = recommendation(shuffled)["centered_load_deflection_comparison"]
    assert comparison["installed_span_mm"] == 149.95
    assert comparison["load_offset_from_midspan_mm"] == 0
    assert F(comparison["load_exact_n"]) == F("101.027775")
    for field in ("failed_grade", "verified_grade", "nearest_unresolved_grade"):
        peak = comparison[field]
        oracle = drawing._offset_pin_screen(13.876,.01,F("101.027775"),200,(15,20.10971),
            F("149.95"),0,(95000,F(peak["nominal_n_mm"])*F(".95")))
        assert peak["peak_displacement_um"] == pytest.approx(oracle["peak_displacement_um"],abs=1e-10)
        assert peak["position_from_left_mm"] == pytest.approx(oracle["peak_position_from_left_mm"],abs=1e-10)
    assert comparison["reduction_from_failed_um"] > 0
    witness = recommendation(shuffled)["failed_grade_witness_comparison"]
    assert not witness["failed_grade"]["passes"] and witness["verified_grade"]["passes"]
    for key in ("installed_span_mm","load_offset_mm","load_position_from_left_mm"):
        assert witness["failed_grade"][key] == witness["verified_grade"][key]
    assert witness["failed_grade"]["load_offset_mm"] != 0
    assert witness["adjusted_displacement_limit_um"] == pytest.approx(20.09971)
    for key, status, margin in (("failed_grade","failed",-.0029327781),
                                ("nearest_unresolved_grade","unresolved",.0000470148),
                                ("verified_grade","verified",.0029645822)):
        assert witness[key]["full_range_overload_status"] == status
        assert witness[key]["local_displacement_margin_um"] == pytest.approx(margin,abs=1e-10)
    assert recommendation(shuffled) == dict(failed_grade_witness_comparison=witness,centered_load_deflection_comparison=comparison,failed_nominal_n_mm=94000,next_verified_nominal_n_mm=96000,
                                            nearest_intervening_unresolved_n_mm=95000,
                                            verified_minus_failed_nominal_n_mm=2000,
                                            verified_minus_nearest_unresolved_nominal_n_mm=1000)
    resolved = run([95000,96000,94000], 8)
    assert recommendation(resolved)["next_verified_nominal_n_mm"] == 95000
    assert recommendation(resolved)["nearest_intervening_unresolved_n_mm"] is None
    assert recommendation(resolved)["verified_minus_failed_nominal_n_mm"] == 1000
    assert recommendation(resolved)["verified_minus_nearest_unresolved_nominal_n_mm"] is None
    missing = recommendation(run([95000,94000],0))
    assert missing["nearest_intervening_unresolved_n_mm"] == 95000
    assert missing["centered_load_deflection_comparison"] is None
    assert missing["next_verified_nominal_n_mm"] is None
    assert missing["verified_minus_failed_nominal_n_mm"] is None
    assert missing["verified_minus_nearest_unresolved_nominal_n_mm"] is None


def test_stress_limited_overload_witness_without_stiffer_replacement():
    from fractions import Fraction as F
    catalog = drawing._installed_right_support_sizing(13.876,.01,101,200,(14.47,25),F("149.9"),
        F(".05"),(100000,50000),catalog=[94000,96000],shortfall=.05,left_shortfall=.05,
        search_range=10,overload_factor=1.000275,shared_budget=0)["catalog"]
    for row in catalog["overload_selection"]["replacements_for_failed_grades"]:
        witness = row["failed_grade_witness_comparison"]
        site = witness["failed_grade"]
        assert witness["upper_constraint"] == "stress" and witness["verified_grade"] is None
        assert site["load_offset_mm"] == 0 and site["displacement_passes"] and not site["stress_passes"]
        expected = 8*101.027775*149.95/(math.pi*(13.876-.01)**3)
        sizing = witness["local_stress_diameter_sizing"]
        nominal = sizing["minimum_nominal_mm"]
        assert nominal == pytest.approx((8*101.027775*149.95/(math.pi*14.47))**(1/3)+.01)
        assert sizing["replay"]["passes"]
        lower = drawing._offset_pin_screen(math.nextafter(nominal,0),.01,F("101.027775"),200,
            (14.47,25),F("149.95"),0,(95000,F(site["nominal_n_mm"])*F(".95")))
        assert not lower["stress_passes"]
        assert witness["bending_stress_limit_mpa"] == 14.47
        assert site["local_bending_stress_margin_mpa"] == pytest.approx(14.47-expected,abs=1e-12)
    assert len(catalog["overload_selection"]["failed"]) == 2


def test_rounded_stress_repair_can_lose_reserved_pin_clearance():
    from fractions import Fraction as F
    args = (13.876055916407132,13.89,F(".001"),.01)
    def replay(margins):
        return drawing._rounded_pin_replay(*args,margins,F(1),.005,[91,93],F("101.027775"),
            200,(14.47,25),[F("149.85"),F("149.95")],10,(95000,89300))
    failed = replay([F("-.002"),F("-.001")])
    assert failed["nominal_diameter_mm"] == 13.877 and failed["structural_status"] == "verified"
    assert min(failed["pin_clearance_margins_mm"]) == pytest.approx(-.0005)
    assert not failed["verified"]
    repair = failed["symmetric_pin_tolerance_repair"]
    assert repair["verified"] and repair["drawing_tolerance_mm"] == .008
    assert min(repair["pin_clearance_margins_mm"]) >= 0
    maximum = repair["maximum_tolerance_mm"]
    original_margin = F("-.002")-(F(13.877)-F(13.89))/2-F(.005)
    assert original_margin+(F(.01)-F(maximum))/2 >= 0
    assert original_margin+(F(.01)-F(math.nextafter(maximum,math.inf)))/2 < 0
    assert not replay([F("-.02"),F(0)])["symmetric_pin_tolerance_repair"]["feasible_at_zero_tolerance"]
    assert replay([F(0),F(0)])["verified"]


def test_compare_repaired_pin_reuses_known_grade(monkeypatch):
    from fractions import Fraction as F
    calls = []
    original = drawing._pin_load_position_search
    def trace(*args):
        calls.append(args[-1][1])
        return original(*args)
    checks = [drawing._repaired_span_check(13.877,.009,F("101.027775"),200,(14.47,F("20.09971")),
              span,10,(95000,91200)) for span in (F("149.85"),F("149.95"))]
    monkeypatch.setattr(drawing,"_pin_load_position_search",trace)
    rows = drawing._compare_repaired_pins({(13.877,.009):([.000184,.000330],{96000:checks})},
        [96000,94000],F("101.027775"),200,(14.47,F("20.09971")),(F("149.85"),F("149.95")),
        10,95000,F(".95"))
    assert calls == [89300,89300]
    assert rows[0]["lowest_verified_nominal_n_mm"] == 94000
    for grade in rows[0]["candidates"]:
        assert 0 < F(grade["structural_headroom_lower_bound_n"]) <= F(grade["safe_load_n"])-F("101.027775")
        assert grade["safe_load_n"] <= grade["upper_load_n"]
        assert grade["safe_limiting_span_mm"] == 149.95


def test_support_capacity_order_requires_strict_interval_separation():
    def option(grade,lo,hi,ok=True):
        return dict(nominal_support_n_mm=grade,safe_load_n=lo,upper_load_n=hi,verified=ok)
    for upper in (10.,11.):
        rows = [option(1,9,upper),option(2,10,12),option(3,20,25,False)]
        result = drawing._support_capacity_order(rows)
        assert result["unique_capacity_leader_n_mm"] is None
        assert result["possible_highest_verified_grades_n_mm"] == [1,2]
    rows[0]["upper_load_n"] = math.nextafter(10.,0.)
    assert drawing._support_capacity_order(rows)["unique_capacity_leader_n_mm"] == 2
    assert drawing._support_capacity_order([])["possible_highest_verified_grades_n_mm"] == []


def test_required_capacity_gain_uses_both_opposing_bounds():
    options = [dict(nominal_support_n_mm=k,safe_load_n=l,upper_load_n=h,verified=True)
               for k,l,h in ((10,100,102),(20,101,104),(30,105,106))]
    def statuses(gain):
        return [(r["gain_lower_n"],r["gain_upper_n"],r["status"]) for r in
                drawing._support_capacity_order(options,gain)["upgrade_gain"]["candidates"]]
    assert statuses(3) == [(-1,4,"unresolved"),(3,6,"verified")]
    assert statuses(4)[0][-1] == "unresolved"
    assert statuses(4.01)[0][-1] == "failed"
    with pytest.raises(ValueError,match="capacity gain"):
        drawing.check_collision_fit(None,20,13,pin_min_capacity_gain_n=-1)


def test_repaired_pin_gain_refinement_resolves_or_preserves_uncertainty():
    from fractions import Fraction as F
    for budget,status in ((1,"unresolved"),(8,"failed")):
        report = drawing._compare_repaired_pins({(13.877,.009):([.000184,.000330],{})},
            [94000,96000],F("101.027775"),200,(14.47,F("20.09971")),(F("149.85"),F("149.95")),
            10,95000,F(".95"),.001,budget)[0]["capacity_order"]["upgrade_gain"]
        row = report["candidates"][0]
        initial = report["refinement"]["initial_candidates"][0]
        assert initial["status"] == "unresolved" and row["status"] == status
        assert initial["gain_lower_n"] <= row["gain_lower_n"] <= row["gain_upper_n"] <= initial["gain_upper_n"]
        assert report["refinement"]["grades"] == [dict(nominal_support_n_mm=94000,bisections_by_span=[budget]*2)]
