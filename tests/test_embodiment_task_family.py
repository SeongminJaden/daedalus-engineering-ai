import copy
import json
from pathlib import Path
import subprocess
import sys

from projects.manipulator.embodiment_task_family import digest, generate


def test_frozen_manifest_and_per_task_hashes():
    result = generate()
    root = Path(__file__).resolve().parents[1]
    expected = (root/"docs/physical_ai/embodiment-task-family-v1.json").read_bytes()
    cli = subprocess.run([sys.executable,"-m","projects.manipulator.embodiment_task_family"],cwd=root,
                         capture_output=True,timeout=10,check=True)
    assert cli.stdout == expected
    assert result == json.loads(expected)
    manifest_hash = result.pop("spec_sha256")
    assert digest(result)==manifest_hash
    changed = copy.deepcopy(result)
    changed["tasks"][0]["finish"]["position_m"][0]+=.001
    assert digest(changed)!=manifest_hash
    for task in result["tasks"]:
        pinned = task.pop("task_sha256")
        assert digest(task)==pinned


def test_split_is_grouped_and_targets_are_distinct_from_original_endpoints():
    spec = generate()
    tasks = spec["tasks"]
    assert len(tasks)==len({t["task_id"] for t in tasks})==4
    prior = {(.46,.20,.04),(.42,.24,-.035),(.85,.20,.04)}
    points = [tuple(t[k]["position_m"]) for t in tasks for k in ("start","finish")]
    assert len(set(points))==8 and set(points).isdisjoint(prior)
    groups = [{r["lineage"] for r in tasks if r["split"]==s} for s in ("development","reserved")]
    assert all(groups) and groups[0].isdisjoint(groups[1])
    assert all(t["start"]["extrinsic_xyz_deg"]!=t["finish"]["extrinsic_xyz_deg"] for t in tasks)
    assert spec["evaluator_only"]["physical_payload_kg"]==.55
    assert "physical_payload_kg" not in spec["controller"]


def test_generator_requires_only_python_standard_library():
    root = Path(__file__).resolve().parents[1]
    cmd = [sys.executable,"-S","-m","projects.manipulator.embodiment_task_family"]
    run = subprocess.run(cmd,cwd=root,capture_output=True,timeout=10,check=True)
    assert json.loads(run.stdout)["provenance"]["execution"]=="specification_only"
