import json
import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from projects.manipulator import embodiment_fixture_tcp as tcp


def test_rotated_end_frame_and_nonzero_offset():
    end=np.eye(4)
    end[:3,3]=[.7,.2,.1]
    end[:3,:3]=Rotation.from_euler("z",90,degrees=True).as_matrix()
    tool=end.copy()
    tool[:3,3]+=[0.,.4,0.]
    bend=np.array([0.,.002,0.])
    angle=.01
    row=tcp.propagate(end,tool,bend,np.array([0.,0.,angle]))
    np.testing.assert_allclose(row["linear_tool_displacement_base_m"],[-.002-.4*angle,0.,0.],atol=1e-15)
    np.testing.assert_allclose(row["finite_tool_displacement_base_m"],[-.002-.4*np.sin(angle),.4*(np.cos(angle)-1),0.],atol=1e-15)
    assert row["linear_vs_finite_error_m"]<=row["remainder_bound_m"]+row["numerical_guard_m"]
    at_pivot=tcp.propagate(end,end,bend,np.array([0.,0.,angle]))
    assert at_pivot["linear_tool_displacement_m"]==pytest.approx(.002)


def test_compared_frozen_cases_and_hash_guard(monkeypatch):
    archive=json.loads((tcp.ROOT/"embodiment-fixture-tcp-v1.json").read_text())
    rows=[s for c in archive["cases"] for s in c["knots"]]
    assert len(rows)==104 and all(s["solved"] for s in rows)
    assert {c["task_id"] for c in archive["cases"]}==set(tcp.DEVELOPMENT_IDS)
    assert max(r["linear_vs_finite_error_m"] for r in rows)<1e-10
    monkeypatch.setattr(tcp,"GRAVITY_SHA256","corrupt")
    with pytest.raises(ValueError,match="digest"):
        tcp.study()
