import json
import math
import pytest
from projects.manipulator import embodiment_arch_base_compliance_readiness as audit


def test_archive_and_blocked_roster():
    data = audit.study()
    fixed = audit.registered.path.prior.height.baseline.local.base.fixed
    path = fixed.bc.ROOT / "embodiment-arch-base-compliance-readiness-v1.json"
    assert (json.dumps(data,indent=2,allow_nan=False)+"\n").encode() == path.read_bytes()
    assert len(data["cases"]) == 24
    for c in data["cases"]:
        assert c["compliance_m_per_n"] is None and c["displacement_m"] is None
        assert len(c["sites"]) == 4
        for s in c["sites"]:
            assert s["shoulder_to_distal_center_m"] == pytest.approx(math.hypot(.15,.15))
            assert s["shoulder_to_outer_box_m"] == pytest.approx(.15 - c["height_mm"]/2000)


def test_exact_cad_point_distance_at_each_height():
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.gp import gp_Pnt
    stock = audit.registered.path.prior.height.baseline
    arm = stock.local.base.fixed.bc.build_arm()
    kernel = stock.cad.require_kernel()
    for height in audit.HEIGHTS_MM:
        col = arm.link("base_column")
        sec = col.genome.section
        sec.outer_height_m = height/1000
        solid = stock.cad.build_solid(col.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,
                                      kernel,link_frame=True)
        witness = audit.shoulder_geometry(arm,[0.]*6)
        point = gp_Pnt(*(1000*x for x in witness["shoulder_local_m"]))
        dist = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(point).Vertex(),solid.wrapped)
        assert dist.IsDone() and dist.Value()/1000 == pytest.approx(witness["shoulder_to_outer_box_m"])
