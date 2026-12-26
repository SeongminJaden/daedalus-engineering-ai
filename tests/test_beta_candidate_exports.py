import json
from pathlib import Path

import pytest

from scripts import export_app_gripper_refinement as app
from scripts import export_web_channel_candidate as web


@pytest.mark.parametrize("module,manifest,filename", [
    (web, "web-channel-candidate-manifest-v1.json", "channel-candidate.glb"),
    (app, "app-gripper-refined-manifest-v1.json", "gripper-refined.glb"),
])
def test_candidate_exports_are_pinned_and_never_overwrite(tmp_path, module, manifest, filename):
    report = module.export(tmp_path)
    assert report == json.loads(Path("docs/physical_ai", manifest).read_text())
    blob = (tmp_path / filename).read_bytes()
    assert blob[:4] == b"glTF"
    assert web.spacing.digest(blob) == report["glb_sha256"]
    with pytest.raises(FileExistsError):
        module.export(tmp_path)
    assert (tmp_path / filename).read_bytes() == blob
