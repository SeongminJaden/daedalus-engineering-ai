import pytest
import trimesh

from scripts.workcell_label_transfer import ROOT, sample, summarize


@pytest.fixture(scope="module")
def reference():
    return sample(trimesh.load_scene(ROOT/"complex-workcell-001.glb", process=False))


def test_identity_and_missing_component(reference):
    result = summarize(reference, reference)
    assert sum(row["both"] for row in result.values()) == 1080
    scene = trimesh.load_scene(ROOT/"complex-workcell-001.glb", process=False)
    scene.delete_geometry("pin-12-0")
    result = summarize(reference, sample(scene))
    assert result["pin"]["mismatched_owners"] == {"bench": 9}
    assert result["pin"]["both"] == 423


def test_separate_label_and_range_failures(reference):
    depths, names = (a.copy() for a in reference)
    names[0, 0] += "_1"
    names[0, 1] += "_other"
    depths[0, 2] -= .001
    row = summarize(reference, (depths, names))["roller"]
    assert row["both"] == 214 and row["depth_pass"] == row["name_match"] == 215
    with pytest.raises(ValueError):
        summarize((depths, names), reference)
