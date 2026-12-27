from pathlib import Path

import pytest
import trimesh

from scripts.screen_beta_volume_report import eligibility, evaluate, pair, ROOT, PAIRS


def require_archive():
    if any(not (ROOT / "artifacts/beta" / path).is_file()
           for _, src, ret in PAIRS.values() for path in (src, ret)):
        pytest.skip("Authorized local WEB archives are not installed")


def test_archived_open_and_nested_closed_controls():
    require_archive()
    a, b = pair(388), pair(386)
    assert a["expected_volume"] == "unavailable"
    assert a["meshes"]["source"]["boundary_edges"] == 512
    assert b["expected_volume"] == "numeric"
    assert b["meshes"]["source"]["shells"] == 2
    assert b["meshes"]["source"]["volume_cm3"] == pytest.approx(168, abs=.001)
    display = dict(job=388, source_sha256=a["meshes"]["source"]["sha256"],
                   returned_sha256=a["meshes"]["returned"]["sha256"],
                   surface_p95_percent=.01, area_change_percent=.01,
                   volume_change_percent=None, volume_unavailable_reason="open surface")
    assert evaluate(a, display)["display_status"] == "consistent_with_screen"
    assert not evaluate(a, display)["service_fix_verified"]
    bad = dict(display, volume_change_percent=-145454.31)
    assert evaluate(a, bad)["display_status"] == "review_required"
    with pytest.raises(ValueError):
        evaluate(a, dict(display, source_sha256="0"*64))
    assert evaluate(a, dict(display, surface_p95_percent=-1))["display_status"] == "review_required"


def test_closed_volume_requires_numeric_and_consistent_orientation():
    mesh = trimesh.creation.box()
    mesh.faces[0] = mesh.faces[0, ::-1]
    assert eligibility(mesh.export(file_type="glb"))["status"] == "unresolved_orientation_or_degeneracy"
    require_archive()
    b = pair(386)
    display = dict(job=386, source_sha256=b["meshes"]["source"]["sha256"],
                   returned_sha256=b["meshes"]["returned"]["sha256"],
                   surface_p95_percent=.01, area_change_percent=.01,
                   volume_change_percent=.01, volume_change_decimals=2)
    assert evaluate(b, display)["display_status"] == "consistent_with_screen"
    assert evaluate(b, dict(display, volume_change_percent=True))["display_status"] == "review_required"
    assert evaluate(b, dict(display, volume_change_percent=None))["display_status"] == "review_required"
    assert evaluate(b, dict(display, volume_change_percent=0.))["display_status"] == "review_required"
    assert evaluate(b, dict(display, volume_change_percent=0., volume_change_decimals=1))["display_status"] == "consistent_with_screen"
    assert evaluate(b, dict(display, volume_change_decimals=None))["display_status"] == "review_required"
    assert evaluate(b, dict(display, volume_change_decimals=True))["display_status"] == "review_required"
