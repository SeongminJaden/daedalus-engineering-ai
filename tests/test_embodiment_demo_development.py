import json
from pathlib import Path

from projects.manipulator.embodiment_demo import demo_rows, load_demo
from projects.manipulator.embodiment_demo_split_audit import audit
from projects.manipulator.embodiment_policy import policy_rows

DATA = Path(__file__).resolve().parents[1] / "docs/physical_ai"
DEMO = DATA / "embodiment-demo-development-v1.json"
POLICY = DATA / "embodiment-policy-v1.json"
ARCHIVES = [DATA/f"embodiment-{kind}-development-evaluation-v1.jsonl" for kind in ("demo","policy")]


def test_distinct_trajectory_and_whole_demo_split():
    doc,_ = load_demo(DEMO,"development")
    assert doc["provenance"]["kind"]=="synthetic" and doc["frame"]=="arm_base"
    assert doc["units"]=={"position":"m","time":"s"} and len(doc["samples"])==4
    held = DATA/"embodiment-demo-v1.json"
    frozen,_ = load_demo(held,"held_out")
    assert {tuple(r["xyz"]) for r in doc["samples"]}.isdisjoint(tuple(r["xyz"]) for r in frozen["samples"])
    prior_cartesian = {tuple(json.loads(line)["target_world_m"])
                       for line in (DATA/"embodiment-cartesian-v1.jsonl").read_text().splitlines()}
    prior_paths = json.loads((DATA/"embodiment-cartesian-path-transfer-v1.json").read_text())
    prior_cartesian.update(tuple(point) for record in prior_paths["records"] for point in record["target_base_m"])
    assert {tuple(r["xyz"]) for r in doc["samples"]}.isdisjoint(prior_cartesian)
    archives = ARCHIVES + [DATA/f"embodiment-{k}-evaluation-v1.jsonl" for k in ("demo","policy")]
    report = audit([held,DEMO],archives)
    assert report["independent_groups"]==2 and report["duplicate_sources"]==0
    assert {g["split"] for g in report["groups"].values()}=={"development","held_out"}
    assert [r["rows"] for r in report["checked_outputs"]]==[12]*4


def test_reproduce_and_pair_every_site_design_and_policy_action():
    rows = []
    for path,generated in zip(ARCHIVES,[demo_rows(DEMO,"development"),policy_rows(POLICY,DEMO,"development")]):
        archived = [json.loads(line) for line in path.read_text().splitlines()]
        assert archived==json.loads(json.dumps(list(generated)))
        assert len({r["row_id"] for r in archived})==12
        assert {(r["sample"],r["forearm_change_m"]) for r in archived}=={
            (i,delta) for i in range(4) for delta in (-.02,0,.02)}
        rows.append({(r["pair_id"],r["design_sha256"]):r for r in archived})
    direct,policy = rows
    assert direct.keys()==policy.keys()
    for key,r in direct.items():
        p = policy[key]
        assert p["kind"]=="synthetic_fixture" and p["trajectory_group_id"]==r["trajectory_group_id"]
        assert p["observation"][1]==r["target_m"] and p["time_s"]==r["time_s"]
        for result in (r,p["command_screen"]):
            assert result["success"] and result["within_joint_limits"]
            assert min(result["output_headroom_nm"]) >= 0
        assert p["success"] and p["goal_error_m"] <= .005
