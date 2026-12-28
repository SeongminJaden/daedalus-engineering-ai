import json
from pathlib import Path

import pytest

from scripts import encoder_reference_guard as guard


def test_guard_against_exhaustive_endpoint_displacement():
    report = guard.report()
    assert report == json.loads(Path("docs/physical_ai/encoder-web-615-reference-guard.json").read_text())
    for row in report["rows"]:
        n = row["residual"]
        budget = row["max_unambiguous_error_counts"]
        for e in (budget, budget + 1):
            outcomes = {guard.joint.displacement(n + i) <= .5 for i in range(-e, e + 1)}
            expected = "ambiguous" if len(outcomes) == 2 else ("within" if True in outcomes else "outside")
            assert guard.classify(-n, e, 81) == expected
            assert (expected == "ambiguous") == (e > budget)


def test_guard_rejects_wrap_and_negative_bound():
    for args in ((102400, 1), (0, -1)):
        with pytest.raises(ValueError):
            guard.classify(*args, 81)
