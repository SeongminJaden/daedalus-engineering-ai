import json

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_base_alignment as m


def test_no_kernel_still_checks_analytic_control_and_inertia(monkeypatch):
    monkeypatch.setattr(m, "find_kernel", lambda: None)
    d = m.study()
    assert d["kernel"] is None
    a, b = (d["cases"][name] for name in ("original","aligned"))
    assert a["cad"] is None and b["cad_vs_model"] is None
    assert a["analytic_distal_face_to_shoulder_m"] == pytest.approx(np.sqrt(2)*.15)
    assert b["analytic_distal_face_to_shoulder_m"] == 0.
    assert a["properties"]["mass_kg"] == b["properties"]["mass_kg"] == pytest.approx(.6885)
    assert b["properties"]["com_m"] == [0.,.075,0.]
    assert a["matches_default_com_and_tensor"] and not b["matches_default_com_and_tensor"]
    for k in d["frozen_knots"]:
        assert k["max_change_outside_yaw_diagonal"] == 0.
        assert k["original_base_yaw_total_kg_m2"]-k["aligned_base_yaw_total_kg_m2"] == pytest.approx(.0043318125)


def test_actual_cad_face_mass_and_inertia():
    kernel = m.find_kernel()
    if kernel is None:
        pytest.skip("Optional CAD kernel unavailable")
    d = m.study()
    archived = json.loads((m.matched.fb.bc.ROOT/"embodiment-behavior-clone-base-alignment-v1.json").read_text())
    m.matched.fb.bc.verify(archived)
    for name, row in d["cases"].items():
        residual = row["cad_vs_model"]
        assert residual["mass_kg"] < 1e-12 and residual["com_m"] < 1e-12
        assert residual["max_tensor_entry_kg_m2"] < 1e-12
        assert residual["proximal_face_error_m"] < 1e-12
        assert residual["distal_face_to_shoulder_m"] == pytest.approx(row["analytic_distal_face_to_shoulder_m"],abs=1e-12)
        assert row["properties"] == archived["cases"][name]["properties"]
