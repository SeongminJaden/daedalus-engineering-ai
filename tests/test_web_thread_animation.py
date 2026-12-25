import json
from pathlib import Path

import numpy as np
import pytest

from scripts.audit_web_thread_animation import audit
from scripts.prepare_web_thread_animation import animated, sample


def test_clip_reproduces_and_preserves_coupled_clearance():
    report = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-thread-animation-v1.json"
    assert report == json.loads(path.read_text())
    assert min(r["min_gap_mm"] for r in report["rows"]) > .119
    assert all(r["negative_samples"] == 0 for r in report["rows"])
    assert not report["exact_matches"] and not report["archived_scenes"]["matching_jobs"]
    assert not report["submission_authorized"]


def test_clip_time_domain_and_rotation():
    blob, _ = animated()
    _, rotation = sample(blob, .25)
    assert np.allclose(rotation @ [1,0,0], [0,0,-1], atol=1e-6)
    for time in (-.1, 1.1, float("nan")):
        with pytest.raises(ValueError):
            sample(blob, time)
