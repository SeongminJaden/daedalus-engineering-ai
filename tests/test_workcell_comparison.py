import json

from scripts.workcell_comparison import ROOT, compare, load, placement_checks


def test_local_controls_and_identity():
    saved = json.loads((ROOT/"workcell-comparison-400.json").read_bytes())
    result = compare((ROOT/"complex-workcell-001.glb").read_bytes())
    assert not result["matches_web_400"] and saved["matches_web_400"]
    assert result["candidate"] == result["source"] == saved["source"]
    assert result["local"] == saved["local"]
    for role in ("source", "local"):
        assert result[role]["bushings"]["closed_and_clear"] == 36
        assert result[role]["loaded_label_depth_pass"] == 1080
        assert result[role]["empty_floor_pass"] == 3456


def test_do_not_accept_moved_or_missing_part_as_clear():
    scene = load((ROOT/"complex-workcell-001.glb").read_bytes())
    key = "bushing-0-0"
    center = scene.geometry[key].bounds.mean(axis=0)
    scene.geometry[key].apply_translation([.1,0,0])
    assert placement_checks(scene, {key:center})["status"] == "registration_review"
    scene.delete_geometry(key)
    assert placement_checks(scene, {key:center})["status"] == "missing_placements"


def test_web_totals_trace_to_individual_audits():
    def read(name):
        return json.loads((ROOT/name).read_bytes())
    web = read("workcell-comparison-400.json")["candidate"]
    labels = read("workcell-labels-400-v1.json")
    tray = read("workcell-empty-tray-400.json")["candidate"]
    inertia = read("bushing-inertia-400-415-v1.json")["workcell"]
    assert web["sha256"] == labels["candidate_sha256"] == tray["sha256"] == inertia["sha256"]
    assert web["loaded_label_depth_pass"] == sum(g["both"] for g in labels["groups"].values())
    assert web["empty_floor_pass"] == sum(g["passed"] for g in tray["rings"])
    assert web["bushings"]["closed"] == sum(bool(g["solid"]) for g in inertia["parts"].values())
    assert max(web["bushings"]["radial_gap_um"].values()) < 0
