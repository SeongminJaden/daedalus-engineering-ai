import copy
import pytest

from scripts.draft_workcell_camera_issue import draft
from scripts.screen_workcell_camera_return import GRID, NODES, VIEWS, PINS


def fixture():
    rows = [dict(node=n, view=v, transitions={"visible_to_visible": GRID**2},
                 max_paired_visible_depth_error_mm=0.) for n in NODES for v in VIEWS]
    rows[0]["max_paired_visible_depth_error_mm"] = .04
    packet = dict(schema="daedalus.web_high_detail_review.v1", track="web",
                  source_sha256=PINS[tuple(PINS)[1]], output_sha256="a"*64,
                  camera=dict(status="sampled", samples=rows))
    witness = dict(schema="daedalus.workcell_camera_witness.v1", status="sampled",
                   source_sha256=packet["source_sha256"], candidate_sha256="a"*64,
                   node=NODES[0], view=next(iter(VIEWS)), kind="depth",
                   witness=dict(ray_index=32, depth_error_mm=.04))
    return packet, witness


def test_draft_requires_matching_failed_evidence():
    packet, witness = fixture()
    result = draft(packet, witness, .001)
    assert result["status"] == "local_draft" and not result["submission_authorized"]
    assert "0.040000000 mm" in result["markdown"]
    for key, value in (("candidate_sha256", "b"*64), ("view", "unknown")):
        bad = copy.deepcopy(witness)
        bad[key] = value
        with pytest.raises(ValueError):
            draft(packet, bad, .001)
    with pytest.raises(ValueError):
        draft(packet, witness, .1)
