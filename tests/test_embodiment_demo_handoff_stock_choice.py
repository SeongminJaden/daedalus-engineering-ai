import json
from collections import Counter

from projects.manipulator import embodiment_demo_handoff_stock_choice as study

ARCHIVE = study.choice.prior.gate.data/"embodiment-demo-handoff-stock-choice-v1.json"


def test_pose_identity_and_pair_rosters():
    d = json.loads(ARCHIVE.read_bytes())
    digest = study.choice.prior.sim._digest
    for key,pose in d["poses"].items():
        assert key==digest([pose["design_sha256"],pose["q_rad"]])
        assert len({tuple(p["pair"]) for p in pose["pairs"]})==15
        assert sum(p["adjacent"] for p in pose["pairs"])==5
    for candidate in d["candidates"]:
        for b in candidate["branches"].values():
            assert [r["tick"] for r in b["samples"]]==list(range(6,28))
            pairs = [p for r in b["samples"] for p in d["poses"][r["pose_id"]]["pairs"]]
            assert b["nonadjacent_counts"]==Counter(p["status"] for p in pairs if not p["adjacent"])
            assert b["adjacent_counts"]==Counter(p["status"] for p in pairs if p["adjacent"])


def test_independent_shape_witness_per_arm():
    d = json.loads(ARCHIVE.read_bytes())
    sim = study.choice.prior.sim
    kernel = study.stock.cad.require_kernel()
    for candidate in d["candidates"]:
        arm = sim._changed_forearm_length(sim.build_arm(),candidate["change_m"])
        assert sim._digest(arm.model_dump(mode="json")) == candidate["design_sha256"]
        b = candidate["branches"]["teacher"]
        t = b["failed_ticks"][0] if b["failed_ticks"] else 27
        sample, = [r for r in b["samples"] if r["tick"]==t]
        pose = d["poses"][sample["pose_id"]]
        assert study.stock.contacts(arm,pose["q_rad"],kernel)==pose["pairs"]


def test_sampled_decision_from_source_objectives():
    d = json.loads(ARCHIVE.read_bytes())
    p = study.choice.prior.load(*study.SOURCE)
    allowed = {c["design_sha256"] for c in d["candidates"] if all(
        all(p["status"]=="positive_gap" for r in b["samples"] for p in d["poses"][r["pose_id"]]["pairs"]
            if not p["adjacent"]) for b in c["branches"].values())}
    assert d["tracking_only"]==p["registered"]
    assert d["with_sampled_stock"]==study.choice.choose([c for c in p["candidates"] if c["design_sha256"] in allowed],.005)
    assert d["with_sampled_stock"]["eligible_changes_m"]==[]
    for c, count in zip(d["candidates"], (19,5,11), strict=True):
        for b in c["branches"].values():
            assert b["nonadjacent_counts"]["positive_material_overlap"]==count
            assert {tuple(p["pair"]) for r in b["samples"] for p in d["poses"][r["pose_id"]]["pairs"]
                    if not p["adjacent"] and p["status"]!="positive_gap"}=={("base_column","forearm")}
