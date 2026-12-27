import json

import pytest

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.check_workcell_source_collision import collisions
from scripts import review_app_bound_workcell_fit as app
from scripts import review_web_high_detail_receipt as web


def test_exact_cross_source_collision_blocks_both_tracks(monkeypatch):
    base, detail = PINS
    a, b = [(ROOT / name).read_bytes() for name in (base, detail)]
    assert collisions({base: a, detail: b}) == []
    assert len(collisions({base: b, detail: a})) == 2
    monkeypatch.setattr(app, "bind_pair", lambda *args: pytest.fail("Swapped output reached review"))
    result = app.review(None, None, None, {base: b, detail: a}, None, None, None, 1)
    assert result["status"] == "review_required" and result["fit"] is None
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                   input_sha256=PINS[detail], output_sha256=PINS[base],
                   run_id="synthetic", build="synthetic", preset="synthetic",
                   receipt_reference="local", settings_sha256=web.sha(b"settings"),
                   quoted_credits=0, posted_debit=0, elapsed_seconds=0)
    with pytest.raises(ValueError, match="other pinned"):
        web.bind(receipt, a)


def test_cross_source_control_records_intentional_difference():
    report = json.loads((ROOT / "workcell-source-confusion-v1.json").read_bytes())
    assert report["identity_changed_decisions"] == 0
    assert report["cross_source_changed_decisions"] == 288
    assert not report["cross_source_unresolved_nodes"]
    assert report["example"]["source_um"] < 0 < report["example"]["supplied_um"]
    with pytest.raises(ValueError):
        collisions({"unknown.glb": b""})
