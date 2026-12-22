import json

import numpy as np
import pytest

from projects.manipulator import embodiment_heldout_interface_readiness as audit


def test_archived_frames_and_interface_evidence():
    result = audit.audit()
    archive = audit.cad.OUTPUT.parents[2] / "docs/physical_ai/embodiment-heldout-interface-readiness-v1.json"
    assert result == json.loads(archive.read_bytes())
    for end, name, x, axis in [("proximal", "j3_elbow", 0., [0, 0, 1]),
                               ("distal", "j4_wrist_roll", .18546153846153846, [1, 0, 0])]:
        rec = result["endpoints"][end]
        assert rec["joint"]["name"] == name
        assert rec["axis_in_forearm"] == axis
        target = np.eye(4)
        target[0, 3] = x
        np.testing.assert_allclose(rec["joint_frame_in_forearm_at_zero"], target, atol=1e-12)
        assert rec["missing_design_inputs"]
    assert result["assembled_step"] is None and result["assembled_mass_kg"] is None


def test_distal_frame_disagrees_with_wrong_stock_length():
    blank = json.loads((audit.cad.OUTPUT / "manifest.json").read_bytes())
    blank["readback"]["bounds_m"][1][0] += .001
    bc = audit.structure.retarget.bc
    arm = bc._changed_forearm_length(bc.build_arm(), .02)
    with pytest.raises(ValueError, match="distal joint origin"):
        audit.frames(arm, blank)
