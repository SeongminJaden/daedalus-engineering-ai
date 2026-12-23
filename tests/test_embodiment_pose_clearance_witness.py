import json
from pathlib import Path
import numpy as np
import pytest
pytest.importorskip("build123d")
from projects.manipulator import embodiment_pose_clearance_witness as m


def test_regenerated_perturbations_against_bound():
    report=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-pose-clearance-witness-v1.json"
    assert report==json.loads(path.read_text())
    assert len(report["cases"])==6
    for i in (0,2,4):
        clean,shifted=report["cases"][i:i+2]
        shifts=np.array(shifted["signed_body_translations_base_mm"])
        np.testing.assert_allclose(np.linalg.norm(shifts,axis=1),.002)
        np.testing.assert_allclose(shifts.sum(axis=0),0)
        assert shifted["distance_mm"]==pytest.approx(clean["distance_mm"]-.004,abs=2e-7)
    assert all(c["above_archived_lower_bound"] and c["common_volume_mm3"]==0 for c in report["cases"])
    assert any(not c["within_gap_requirement"] for c in report["cases"])
