import json
import math
from projects.manipulator import embodiment_stepped_wall_tolerance as m


def test_exact_regeneration():
    assert (json.dumps(m.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==m.ARCHIVE.read_bytes()


def test_paired_gauges_and_nominal_response():
    data=json.loads(m.ARCHIVE.read_bytes())
    low=m.source.radial.previous.pinned(m.paired.ARCHIVE,m.SHA)
    high=m.source.radial.previous.pinned(m.paired.heavy.ARCHIVE,low["source_150g_sha256"])
    for name,g in data["gauges"].items():
        walls=sorted(g["variants"],key=float)
        assert len(walls)==3 and len({v["geometry_sha256"] for v in g["variants"].values()})==3
        assert g["variants"][walls[0]]["mass_kg"]<g["variants"][name]["mass_kg"]<g["variants"][walls[-1]]["mass_kg"]
        for grams,source in (("125",low),("150",high)):
            for i,row in g["marks"][grams].items():
                run=source["cases"][name]["marks"][int(i)]["run"]
                assert row["trace_sha256"]==run["trace_sha256"] and row["sample_count"]==32
                nominal=row["variants"][name]
                witness=nominal["stress_pa"]
                b=next(b for b in run["beam"] if (b["tick"],b["side"])==(witness["tick"],witness["side"]))
                assert math.isclose(witness["value"],b["stress_pa"],rel_tol=1e-12)
                assert math.isclose(nominal["requested_nm"]["value"],run["peak_requested_nm"],abs_tol=1e-10)


def test_unobserved_load_and_frozen_abstentions():
    data=json.loads(m.ARCHIVE.read_bytes())
    g=data["gauges"]["3.5"]
    ctx=data["contexts"]["registered"]
    assert m.screen({"125":g["marks"]["125"]},"3.5",g["variants"]["3.5"]["mass_kg"],ctx["caps"],data["original_limits"])["status"]=="unassessed"
    assert all(c["frozen_status"]=="selector_abstained" for c in data["contexts"].values() if c["frozen_choice"] is None)
