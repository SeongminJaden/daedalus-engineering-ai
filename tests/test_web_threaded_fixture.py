import json
from pathlib import Path

import numpy as np

from scripts.audit_web_threaded_fixture import audit
from scripts.prepare_web_threaded_fixture import PITCH, thread_mesh, thread_radius


def test_thread_period_and_closed_volumes():
    phi = np.linspace(0, 2*np.pi, 31)
    assert np.allclose(thread_radius(.0003, phi), thread_radius(.0003+PITCH, phi))
    assert np.allclose(thread_radius(.0003, phi, clearance=.00012)-thread_radius(.0003, phi), .00012)
    for nut in (False, True):
        mesh = thread_mesh(nut=nut)
        assert mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0


def test_exact_regeneration_and_isolated_phase_control():
    report = audit()
    saved = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-threaded-fixture-v1.json"
    assert report == json.loads(saved.read_text())
    nominal, control = report["nominal"], report["phase_control"]
    assert nominal["sha256"] != control["sha256"]
    assert all(s["min_radial_gap_mm"] > .119 for s in nominal["sections"])
    assert all(s["negative_samples"] > 0 for s in control["sections"] if s["station"] == 0)
    assert all(s["negative_samples"] == 0 for s in control["sections"] if s["station"] != 0)
    for row in (nominal, control):
        assert not row["history"]["exact_matches"]
        assert not row["history"]["archived_scenes"]["matching_jobs"]
    assert report["live_job_list_verified"] is False


def test_obj_corner_matching_preserves_winding():
    from scripts.check_web_threaded_obj import corner_error

    triangle = np.eye(3)
    ref = np.stack([triangle, triangle + 2])
    assert corner_error(ref, np.roll(ref[::-1], 1, axis=1)) == 0
    with np.testing.assert_raises(ValueError):
        corner_error(ref, ref[:, ::-1])
    with np.testing.assert_raises(ValueError):
        corner_error(ref, ref[:1])
    with np.testing.assert_raises(ValueError):
        corner_error(ref, np.stack([triangle, triangle + 10]))
