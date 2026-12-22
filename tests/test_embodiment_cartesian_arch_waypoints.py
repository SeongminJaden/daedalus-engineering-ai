import json
from pathlib import Path

from projects.manipulator import embodiment_cartesian_arch_waypoints as study


def test_reproduce_and_pair_rigid_routes():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-arch-waypoints-v1.json"
    archive = json.loads(path.read_text())
    assert json.loads(json.dumps(study.study())) == archive
    assert len({group["source_task_id"] for group in archive["groups"]}) == 4
    for group in archive["groups"]:
        variants = group["variants"]
        rigid = variants["rigid_control"]
        assert study.family.digest(rigid["rows"]) == group["source_clone_rows_sha256"]
        for name,edit in study.EDITS.items():
            case = variants[name]
            moved = {i for i,(a,b) in enumerate(zip(rigid["targets_base_m"],case["targets_base_m"],strict=True)) if a!=b}
            assert moved==set(edit)
            assert case["rows"][0]==rigid["rows"][0]


def test_unreachable_waypoint_preserves_state_and_subsequent_attempt():
    for group in study.study()["groups"]:
        case = group["variants"]["unreachable_control"]
        prev, remote, last = case["rows"][1:]
        assert not remote["passes"] and not remote["ik"]["success"]
        assert remote["retained_q_rad"]==prev["retained_q_rad"]
        assert last["observed_m"]==prev["achieved_m"] and last["passes"]
        assert not case["passes_all"]
