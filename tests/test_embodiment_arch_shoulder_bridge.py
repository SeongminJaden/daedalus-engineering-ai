import json

import pytest
from projects.manipulator import embodiment_arch_shoulder_bridge as model


def test_exact_bridge_contacts_stock_and_covers_joint_center():
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.gp import gp_Pnt
    kernel = model.stock.cad.require_kernel()
    col = model.fixed.bc.build_arm().link("base_column")
    sec = col.genome.section
    for height in model.readiness.HEIGHTS_MM:
        sec.outer_height_m = height / 1000
        bridge, geometry = model.bridge(kernel, col, [0, .15, 0], 10, 10)
        blank = model.stock.cad.build_solid(col.length_m, sec.outer_width_m, sec.outer_height_m,
                                            sec.wall_thickness_m, kernel, link_frame=True)
        assert model.stock.cad.measure(bridge, blank) == dict(distance_mm=0., common_volume_mm3=0.,
                                                              status="touch_or_unresolved")
        assert bridge.volume == pytest.approx((150 - height / 2) * 100)
        point = BRepBuilderAPI_MakeVertex(gp_Pnt(0, 150, 0)).Vertex()
        distance = BRepExtrema_DistShapeShape(point, bridge.wrapped)
        assert distance.IsDone() and distance.Value() < 1e-8
        assert geometry["centered_foot_contact_area_mm2"] == 50
    with pytest.raises(ValueError):
        model.bridge(kernel, col, [0, .15, 0], 0, 10)


def test_archive_matches_regenerated_endpoint_measurements():
    data = model.study()
    file = model.fixed.bc.ROOT / "embodiment-arch-shoulder-bridge-v1.json"
    assert file.read_bytes() == (json.dumps(data, indent=2, allow_nan=False) + "\n").encode()
    for height, gap in zip(model.readiness.HEIGHTS_MM, [70.22780516, 83.63901887, 99.7827785], strict=True):
        sites = [s for c in data["cases"] if c["height_mm"] == height for s in c["sites"]]
        assert len(sites) == 32
        assert all(s["status"] == "positive_gap" and s["common_volume_mm3"] == 0 for s in sites)
        assert min(s["distance_mm"] for s in sites) == pytest.approx(gap)
