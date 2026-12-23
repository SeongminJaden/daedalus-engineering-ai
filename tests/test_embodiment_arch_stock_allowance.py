import json
import pytest
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere
from OCP.gp import gp_Pnt

from projects.manipulator import embodiment_arch_stock_allowance as screen


def test_archive_reproduction_and_all_pose_pairs():
    report = screen.study()
    root = screen.prior.height.baseline.local.base.fixed.bc.ROOT
    assert (json.dumps(report,indent=2,allow_nan=False)+"\n").encode() == (root/"embodiment-arch-stock-allowance-v1.json").read_bytes()
    assert len({(r["pose_id"], tuple(r["pair"])) for r in report["rows"]}) == 840
    assert len({r["pose_id"] for r in report["rows"]}) == 84
    assert report["first_tested_closure_um"] == 24.9
    assert report["limiting"][0]["pair"] == ["base_column","forearm"]
    assert report["limiting"][0]["critical_radius_um"] == pytest.approx(24.883645)
    assert sum(s["counts"].get("rounding_unresolved",0) for s in report["summary"]) == 0


def test_exact_ball_offsets_against_independent_cad_spheres():
    gap_um = 49.76729
    for count in (0,1,2):
        for r in (24.8,24.9,50.):
            solids = [BRepPrimAPI_MakeSphere(gp_Pnt(x,0,0),1+(r/1000 if i<count else 0)).Shape()
                      for i,x in enumerate((0,2+gap_um/1000))]
            distance = BRepExtrema_DistShapeShape(*solids).Value()
            assert distance == pytest.approx(max(0,gap_um-count*r)/1000,abs=1e-8)
            assert screen.classify(gap_um,count,r) == ("positive_gap" if distance > 1e-8 else "closed")
    assert screen.classify(gap_um,2,gap_um/2) == "rounding_unresolved"
    with pytest.raises(ValueError):
        screen.classify(gap_um,2,-1)
