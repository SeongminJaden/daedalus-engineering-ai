from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_quantization as q


def test_common_origin_intervals():
    y = np.array([-1.32, .005, .222, .222])
    step = .01
    with pytest.raises(ValueError):
        list(q.bins(y, 0))
    for a, b, rounded in q.bins(y, step):
        assert max(abs(y-rounded)) <= step/2 + 1e-12
        for fraction in (.1, .9):
            origin = a + fraction*(b-a)
            shifted = origin + step*np.round((y-origin)/step)
            np.testing.assert_allclose(shifted-rounded, origin-(a+b)/2, atol=1e-12)


def test_only_roller_23_flips_at_coarser_steps():
    root = q.phase.prior.fit.prior.ROOT
    doc = json.loads((root / "workcell-roller-quantization-v1.json").read_text())
    assert doc["parent_sha256"] == q.PARENT == sha256((root / "workcell-roller-phase-bound-v1.json").read_bytes()).hexdigest()
    for row in doc["cases"]:
        for sweep in row["sweeps"]:
            step = sweep["step_um"]
            total = passed = 0.
            for part in sweep["intervals"]:
                a, b = part["origin_interval_mm"]
                assert a == total < b
                total = b
                if part["decision"] == "pass":
                    assert part["upper_mm"] <= .1
                    passed += b-a
                else:
                    assert part["lower_mm"] > .1
            assert total == pytest.approx(step/1000)
            assert passed/total == pytest.approx(sweep["origin_fraction"]["passed"])
            expected = {10: .230054, 20: .492252}.get(step, 0) if row["roller"] == 23 else 0
            assert passed/total == pytest.approx(expected, abs=1e-6)
