import json
from itertools import product

import pytest
from projects.manipulator import embodiment_arch_shoulder_offset as model


def test_connected_geometry_and_unchanged_foot():
    kernel = model.prior.stock.cad.require_kernel()
    arm = model.prior.fixed.bc.build_arm()
    col = arm.link("base_column")
    for h,o,s in product(model.prior.readiness.HEIGHTS_MM, model.OFFSETS_MM, model.SECTIONS_MM):
        shape = model.concept(kernel, h/2, 150, o, s)
        span = 150 - h/2
        expected = 1000 + (span-10)*s*s + 2*abs(o)*s*s
        assert shape.volume == pytest.approx(expected)
        sec = col.genome.section
        stock = model.prior.stock.cad.build_solid(col.length_m,sec.outer_width_m,h/1000,
                                                  sec.wall_thickness_m,kernel,link_frame=True)
        assert model.prior.stock.cad.measure(stock,shape) == dict(distance_mm=0, common_volume_mm3=0,
                                                                  status="touch_or_unresolved")
    with pytest.raises(ValueError):
        model.concept(kernel, 140, 150, 40, 20)


def test_all_pairs_and_archived_failures():
    src = model.prior.fixed.load(*model.SOURCE)
    data = json.loads((model.prior.fixed.bc.ROOT/"embodiment-arch-shoulder-offset-v1.json").read_bytes())
    def key(row):
        return tuple(row[name] for name in ("design_sha256","pair_id","mode","site","q_sha256"))
    original = {key(row):row for row in src["rows"]}
    assert len(data["cases"]) == 768
    assert len(data["summaries"]) == 24
    for summary in data["summaries"]:
        rows = [c for c in data["cases"] if all(summary[k]==c[k] for k in ("height_mm","offset_mm","section_mm"))]
        assert len({key(c) for c in rows}) == len(rows) == 32
        assert summary["clear_endpoints"] == sum(c["endpoint_clear"] for c in rows)
        assert summary["clear_endpoints"] < 32
        for c in rows:
            assert c["links"].keys() == original[key(c)]["links"].keys()
            assert c["links"]["base_column"]["common_volume_mm3"] == 0
            assert c["endpoint_clear"] == all(m["status"] == "positive_gap" for n,m in c["links"].items()
                                              if n != "base_column")
