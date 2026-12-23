from collections import Counter
from itertools import product
import json

import pytest
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.gp import gp_Pnt

from projects.manipulator import embodiment_arch_shoulder_stanchions as model


def test_geometry_has_centered_foot_open_window_and_shoulder_crossbar():
    kernel = model.prior.stock.cad.require_kernel()
    for height, offset, section in product(model.prior.readiness.HEIGHTS_MM, model.OFFSETS_MM, model.SECTIONS_MM):
        bottom = height/2
        shape = model.concept(kernel, bottom, 150, offset, section)
        expected = 1000 + 2*(150-bottom-10)*section**2 + 2*(2*offset-section)*section**2
        assert shape.volume == pytest.approx(expected)
        def distance(point):
            vertex = BRepBuilderAPI_MakeVertex(gp_Pnt(*point)).Vertex()
            solver = BRepExtrema_DistShapeShape(vertex, shape.wrapped)
            assert solver.IsDone()
            return solver.Value()
        assert distance((0,150,0)) < 1e-8
        assert distance((0,bottom,0)) < 1e-8
        assert distance((0,(bottom+150)/2,0)) > 1
        assert shape.bounding_box().size.Z == pytest.approx(2*offset+section)


def test_endpoint_coverage_and_counts():
    archive = model.prior.fixed.bc.ROOT/"embodiment-arch-shoulder-stanchions-v1.json"
    data = json.loads(archive.read_bytes())
    assert len(data["cases"]) == 576 and len(data["summaries"]) == 18
    original = model.prior.fixed.load(*model.SOURCE)
    def key(row):
        return tuple(row[n] for n in ("design_sha256", "pair_id", "mode", "site", "q_sha256"))
    roster = {key(row) for row in original["rows"]}
    for offset,section in product(model.OFFSETS_MM, model.SECTIONS_MM):
        rows = [r for r in data["cases"] if (r["offset_mm"],r["section_mm"]) == (offset,section)]
        assert {key(row) for row in rows} == roster
        assert all(len(row["links"]) == 6 for row in rows)
        for row in rows:
            assert row["links"]["base_column"] == dict(distance_mm=0,common_volume_mm3=0,status="touch_or_unresolved")
            assert row["endpoint_clear"] == all(m["status"] == "positive_gap" for n,m in row["links"].items()
                                                if n != "base_column")
    counts = Counter((r["height_mm"],r["offset_mm"],r["section_mm"]) for r in data["cases"] if r["endpoint_clear"])
    assert all(s["clear_endpoints"] == counts[s["height_mm"],s["offset_mm"],s["section_mm"]]
               for s in data["summaries"])
