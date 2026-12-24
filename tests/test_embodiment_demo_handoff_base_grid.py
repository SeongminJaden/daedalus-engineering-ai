import json

import pytest

from projects.manipulator import embodiment_demo_handoff_base_grid as study

prior = study.repair.source.choice.prior
ARCHIVE = prior.gate.data/"embodiment-demo-handoff-base-grid-v1.json"


def test_grid_identity_mass_and_minimum():
    d = json.loads(ARCHIVE.read_bytes())
    feasible = []
    assert {(c["width_mm"],c["height_mm"]) for c in d["cases"]} == {
        (w,h) for w in (40,45,50,60,90) for h in (90,150,171.5625)}
    for c in d["cases"]:
        w,h,t = (c[k]/1000 for k in ("width_mm","height_mm","wall_mm"))
        assert c["mass_kg"] == pytest.approx(d["density_kg_m3"]*.15*(w*h-(w-2*t)*(h-2*t)))
        assert len(c["poses"]) == len(d["configs"])
        for pairs in c["poses"].values():
            assert len({tuple(p["pair"]) for p in pairs})==15 and sum(p["adjacent"] for p in pairs)==5
        if all(p["status"]=="positive_gap" for pairs in c["poses"].values() for p in pairs if not p["adjacent"]):
            feasible.append(c)
        assert c["passes"] == (c in feasible)
    assert d["minimum_passing_mass_kg"] == min(c["mass_kg"] for c in feasible)
    assert d["lightest_sections_mm"] == [[c["width_mm"],c["height_mm"]] for c in feasible
                                         if c["mass_kg"]==d["minimum_passing_mass_kg"]]


def test_inherited_controls_and_branch_indices():
    d = json.loads(ARCHIVE.read_bytes())
    old = prior.load(*study.SOURCE)
    for c in d["cases"]:
        base, = [t for t in old["trials"] if t["height_mm"]==c["height_mm"]]
        for k,pairs in c["poses"].items():
            comparison = base["poses"][k]["pairs"]
            for p,r in zip(pairs,comparison,strict=True):
                if c["width_mm"]==90. or "base_column" not in p["pair"]:
                    assert p==r
        for name,rows in d["branches"].items():
            assert len(rows)==22
            failed = [r["tick"] for r in rows if any(p["status"]!="positive_gap" for p in c["poses"][r["pose_id"]]
                                                      if not p["adjacent"])]
            assert failed==c["failed_ticks"][name]


def test_independent_all_six_solid_rebuild_at_passing_and_failing_witnesses():
    d = json.loads(ARCHIVE.read_bytes())
    kernel = study.repair.source.stock.cad.require_kernel()
    winner = next(c for c in d["cases"] if c["passes"] and c["mass_kg"]==d["minimum_passing_mass_kg"])
    failed = next(c for c in d["cases"] if not c["passes"] and c["width_mm"]!=90)
    for c in (winner,failed):
        key = min(c["poses"],key=lambda k:min(p["distance_mm"] for p in c["poses"][k] if not p["adjacent"]))
        model = prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02)
        s = model.link("base_column").genome.section
        s.outer_width_m,s.outer_height_m = c["width_mm"]/1000,c["height_mm"]/1000
        assert prior.sim._digest(model.model_dump(mode="json")) == c["design_sha256"]
        assert study.repair.source.stock.contacts(model,d["configs"][key],kernel)==c["poses"][key]
