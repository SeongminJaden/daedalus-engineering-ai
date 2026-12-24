import json
import math
import pytest
from projects.manipulator import embodiment_demo_handoff_base_repair as study

prior = study.source.choice.prior
ARCHIVE = prior.gate.data/"embodiment-demo-handoff-base-repair-v1.json"


def test_controls_inherited_pairs_and_holding():
    data = json.loads(ARCHIVE.read_bytes())
    old = prior.load(*study.SOURCE)
    for trial in data["trials"]:
        assert trial["poses"].keys()==old["poses"].keys()
        for key, pose in trial["poses"].items():
            refs = old["poses"][key]["pairs"]
            assert len(pose["pairs"])==15
            for p,r in zip(pose["pairs"],refs,strict=True):
                assert p["pair"]==r["pair"]
                if trial["height_mm"]==90 or "base_column" not in p["pair"]:
                    assert p==r
            assert max(map(abs,pose["holding_delta_nm"])) < 1e-12


def test_rebuilt_solid_and_mass():
    data = json.loads(ARCHIVE.read_bytes())
    old = prior.load(*study.SOURCE)
    kernel = study.source.stock.cad.require_kernel()
    for t in data["trials"][1:]:
        d = t["designs"][0]
        arm = prior.sim._changed_forearm_length(prior.sim.build_arm(),d["change_m"])
        base = arm.link("base_column")
        section = base.genome.section
        section.outer_height_m = t["height_mm"]/1000
        w,h,wall = section.outer_width_m,section.outer_height_m,section.wall_thickness_m
        assert d["base_mass_kg"] == pytest.approx(data["density_kg_m3"]*base.length_m*(w*h-(w-2*wall)*(h-2*wall)))
        assert prior.sim._digest(arm.model_dump(mode="json"))==d["design_sha256"]
        sample = old["candidates"][0]["branches"]["clone"]["samples"][3]
        key = sample["pose_id"]
        assert study.source.stock.contacts(arm,old["poses"][key]["q_rad"],kernel)==t["poses"][key]["pairs"]


def test_selection_and_failure_ticks_match_all_pair_records():
    data = json.loads(ARCHIVE.read_bytes())
    old = prior.load(*study.SOURCE)
    for t in data["trials"]:
        for c,p in zip(t["designs"],old["candidates"],strict=True):
            for name,b in c["branches"].items():
                failed = [r["tick"] for r in p["branches"][name]["samples"] if any(
                    v["status"]!="positive_gap" for v in t["poses"][r["pose_id"]]["pairs"] if not v["adjacent"])]
                assert failed==b["failed_ticks"]
            assert (c["change_m"] in t["registered_choice"]["eligible_changes_m"]) == c["sampled_pass"]
