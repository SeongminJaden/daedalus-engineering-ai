import json
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from projects.manipulator import embodiment_tcp_pivot as pivot

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-tcp-pivot-v1.json"


def poses(rotations):
    offset = [.012,-.004,.008]
    fixed = [.31,.25,-.04]
    frames = []
    for vector in rotations:
        m = np.eye(4)
        m[:3,:3] = Rotation.from_rotvec(vector).as_matrix()
        m[:3,3] = fixed - m[:3,:3] @ offset
        frames.append(m.tolist())
    return frames,offset,fixed


def test_translated_rotated_local_point_and_inconsistent_contact():
    frames,offset,fixed = poses([[0,0,0],[.2,0,0],[0,0,.35],[0,.4,0]])
    r = pivot.fit(pivot.input_record(frames))
    assert r["rank"] == 6
    np.testing.assert_allclose(r["tcp_flange_m"],offset,atol=1e-14)
    np.testing.assert_allclose(r["pivot_base_m"],fixed,atol=1e-14)
    frames[-1][0][3] += .002
    assert max(pivot.fit(pivot.input_record(frames))["residual_norms_m"]) > .0001


def test_degenerate_motion_and_invalid_frames():
    frames,_,_ = poses([[0,0,0],[.2,0,0],[-.3,0,0]])
    r = pivot.fit(pivot.input_record(frames))
    assert r["status"] == "unobservable" and r["rank"] == 5 and r["tcp_flange_m"] is None
    assert pivot.fit(pivot.input_record([]))["status"] == "missing_observations"
    with pytest.raises(ValueError):
        pivot.fit(dict(pivot.input_record(frames),translation_unit="mm"))
    frames[0][0][0] = -1.
    with pytest.raises(ValueError):
        pivot.fit(pivot.input_record(frames))


def test_archived_fit_excludes_verification_pose():
    result = pivot.study()
    assert ARCHIVE.read_bytes() == (json.dumps(result,indent=2,allow_nan=False)+"\n").encode()
    assert [r["role"] for r in result["records"]] == ["fit","fit","fit","verification"]
    training = [r["base_from_flange"] for r in result["records"][:3]]
    assert pivot.fit(pivot.input_record(training)) == result["fit"]
    assert result["verification"]["withheld_pivot_error_m"] < 1e-12
