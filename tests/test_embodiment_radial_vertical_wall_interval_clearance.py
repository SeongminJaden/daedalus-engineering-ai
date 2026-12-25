import json

import pytest

from projects.manipulator import embodiment_radial_vertical_wall_interval_clearance as study


def test_exact_archive_and_interval_partition():
    report = study.audit()
    text = json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)
    assert study.ARCHIVE.read_bytes() == (text+"\n").encode()
    assert report["pair_interval_counts"] == dict(certified=2800,unresolved=0,witnessed_overlap=0)
    assert [row["tick"] for row in report["intervals"]] == list(range(280))
    for row in report["intervals"]:
        assert len(set(tuple(p["pair"]) for p in row["pairs"])) == 10
        for pair in row["pairs"]:
            spans = [r["span"] for r in pair["leaves"]]
            assert spans[0][0] == 0 and spans[-1][1] == 1
            assert all(a[1]==b[0] for a,b in zip(spans,spans[1:]))
            assert all(r["lower_mm"] > 0 for r in pair["leaves"])


def test_brep_cross_checks_at_tight_interval_and_handoffs():
    data = json.loads(study.ARCHIVE.read_bytes())
    _, states, _, _ = study.route()
    paths = study.prefix.paths
    arm = paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02),(40,80,4))
    measure = study.prefix.timing.physics.schedule.stock_evaluator(arm)
    for tick in (127,128,131,199,200):
        pairs = data["intervals"][tick]["pairs"]
        for fraction in (0.,.25,.5,.75,1.):
            q = states[tick] + fraction*(states[tick+1]-states[tick])
            cad = measure(dict(tick=tick,q_rad=q.tolist()))["pairs"]
            assert len(cad) == len(pairs)
            for actual, record in zip(cad,pairs):
                assert actual["pair"] == record["pair"] and actual["status"]=="positive_gap"
                leaf = next(r for r in record["leaves"] if r["span"][0]<=fraction<=r["span"][1])
                assert actual["distance_mm"] + 1e-6 >= leaf["lower_mm"]
    assert min(l["lower_mm"] for p in data["intervals"][131]["pairs"] for l in p["leaves"]) == pytest.approx(.5460740269)


def test_nonpositive_bound_needs_material_witness(monkeypatch):
    # Deliberately collapse the box witness and inject one synthetic material-overlap control.
    monkeypatch.setattr(study.bounds,"box_projection_margin",lambda *args:dict(projection_margin_m=0.,roundoff_guard_m=0.))
    monkeypatch.setattr(study,"MAX_DEPTH",0)
    monkeypatch.setattr(study,"CAD_BUDGET",1)
    monkeypatch.setattr(study.prefix.timing.physics.schedule,"stock_evaluator",
                        lambda arm:lambda row:dict(pairs=[dict(pair=["base_column","forearm"],
                                                              status="positive_material_overlap",common_volume_mm3=1.)]))
    counts = study.audit()["pair_interval_counts"]
    assert counts == dict(certified=0,witnessed_overlap=1,unresolved=2799)
