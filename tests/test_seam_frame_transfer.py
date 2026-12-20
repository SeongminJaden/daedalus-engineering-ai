import json

import numpy as np

from scripts.seam_frame_transfer import ROOT, study
from scripts.workcell_seam_diagnostics import study as export


def test_inverse_control_and_binary32_depth_loss(tmp_path):
    target = tmp_path / "controls"
    export(target)
    result = study(target)
    assert result == json.loads((ROOT / "workcell-seam-frame-transfer-v1.json").read_bytes())
    rotation = np.array(result["rotation"])
    np.testing.assert_allclose(rotation.T @ rotation, np.eye(3), atol=1e-14)
    assert [c["translation_m"][0] for c in result["cases"]] == [.25, 8., 64.]
    for c in result["cases"]:
        assert len(c["results"]) == 36
        assert max(r["max_error_m"]["inverse64"] for r in c["files"].values()) < 2e-14
        assert (c["max_plane_error_m"] > 1e-6) == (c["translation_m"][0] == 64)
        for row in c["results"]:
            invalid = row["mode"] == "missing_inverse" or (
                row["mode"] == "inverse_glb" and c["max_plane_error_m"] > 1e-6)
            assert row["valid"] is not invalid
            assert row["detected"] is (None if invalid else row["expected"])
