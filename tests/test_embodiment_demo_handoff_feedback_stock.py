import json
from collections import Counter

import numpy as np
import pytest
from projects.manipulator import embodiment_demo_handoff_feedback_stock as study

prior = study.feedback.demand.contract.grid.repair.source.choice.prior
ARCHIVE = prior.gate.data/"embodiment-demo-handoff-feedback-stock-v1.json"


def test_lineage_and_pair_statuses():
    d = json.loads(ARCHIVE.read_bytes())
    source = prior.load(*study.SOURCE)
    assert len(d["cases"])==4
    for c in d["cases"]:
        run, = [r for r in source["branches"][c["branch"]]["runs"] if r["plant_sha256"]==c["plant_sha256"]]
        assert len(c["rows"])==22
        for s,r in zip(c["rows"],run["rows"],strict=True):
            assert prior.sim._digest(r)==s["source_state_sha256"]
            assert s["state_id"]==prior.sim._digest([c["plant_sha256"],r["q_rad"]])
            assert s["tick"]==r["tick"] and len(s["actual_pairs"])==15
        assert c["rows"][0]["actual_pairs"]==c["rows"][0]["reference_pairs"]
        for name,field in (("actual","actual_pairs"),("reference","reference_pairs")):
            p=[p for r in c["rows"] for p in r[field] if not p["adjacent"]]
            assert Counter(x["status"] for x in p)==c[name]["nonadjacent"]
            assert c[name]["first_minimum"]["distance_mm"]==min(x["distance_mm"] for x in p)


def test_independent_pair_rebuild_in_local_coordinates():
    d = json.loads(ARCHIVE.read_bytes())
    cad = study.geometry.cad
    kernel = cad.require_kernel()
    for c in d["cases"]:
        arm = prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02)
        arm.link("base_column").genome.section.outer_height_m=c["height_mm"]/1000
        witness = c["actual"]["first_minimum"]
        row, = [r for r in c["rows"] if r["tick"]==witness["tick"]]
        names = witness["pair"]
        original, = [p for p in row["actual_pairs"] if p["pair"]==names]
        transforms = prior.sim.forward_kinematics(arm,row["q_rad"]).link_transforms
        blanks = []
        for n in names:
            link = arm.link(n)
            s = link.genome.section
            blanks.append(cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,kernel,link_frame=True))
        relative = np.linalg.solve(transforms[names[0]],transforms[names[1]])
        checked = cad.measure(blanks[0],cad._place(blanks[1],relative,kernel))
        assert checked["status"]==original["status"]
        assert checked["distance_mm"]==pytest.approx(original["distance_mm"],abs=1e-7)
        assert checked["common_volume_mm3"]==pytest.approx(original["common_volume_mm3"],abs=1e-6)


def test_reference_and_feedback_clearance_outcomes():
    d = json.loads(ARCHIVE.read_bytes())
    for c in d["cases"]:
        if c["height_mm"]==90:
            assert c["actual"]["failed_ticks"]==c["reference"]["failed_ticks"]==list(range(9,28))
        else:
            assert c["actual"]["nonadjacent"]=={"positive_gap":220}
            assert c["reference"]["first_minimum"]["distance_mm"]==0.66237878
            assert c["actual"]["first_minimum"]==dict(tick=7,pair=["base_column","forearm"],
                distance_mm={"clone":0.78829422,"teacher":0.78827589}[c["branch"]])
