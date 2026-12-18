import json

import numpy as np
import pytest

from scripts.paired_surface_388 import ARCHIVE, baseline, compare


def test_same_and_reflected_displacement():
    ref = json.loads(ARCHIVE.read_bytes())
    src, web = (np.array(ref[k]["residual_mm"]) for k in ("source", "returned"))
    identity = compare(ref, web, 0, 0)
    assert identity["candidate_minus_web"]["rms_mm"] == 0
    reflected = compare(ref, 2*src-web, 0, 0)
    assert reflected["absolute_error_change"]["tied"] == 289
    assert reflected["candidate_minus_web"]["rms_mm"] == pytest.approx(2*ref["web_minus_source"]["rms_mm"])


def test_incomplete_observations_cannot_rank():
    ref = json.loads(ARCHIVE.read_bytes())
    values = np.array(ref["source"]["residual_mm"])
    values[:2] = np.nan
    result = compare(ref, values, 1, 1)
    assert result["paired"] == 287 and "absolute_error_change" not in result
    assert result["candidate_minus_source"]["rms_mm"] is None
    with pytest.raises(ValueError):
        compare(ref, values, 0, 0)


def test_reject_unverified_reference():
    with pytest.raises(ValueError, match="digest"):
        baseline(b"unverified", b"wrong")
