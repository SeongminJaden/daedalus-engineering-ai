import copy
import json
from decimal import Decimal

import pytest

from projects.manipulator import embodiment_annular_tare_dataset as dataset


@pytest.fixture(scope="module")
def panel():
    return dataset.report()


def test_atomic_joint_partition(panel):
    for build, p in (("high_preload", Decimal(".336")), ("low_preload", Decimal(".304"))):
        rows = [row for row in panel["pairs"] if row["build"] == build]
        assert sum(Decimal(row["bounds_nm"][1]) - Decimal(row["bounds_nm"][0]) for row in rows) == Decimal(".040")
        assert rows[0]["kind"] == rows[-1]["kind"] == "point"
        for i, row in enumerate(rows):
            a, b = map(Decimal, row["bounds_nm"])
            assert (a == b) == (i % 2 == 0)
            if i:
                assert a == Decimal(rows[i - 1]["bounds_nm"][1])
            for j, step in enumerate(dataset.STEPS):
                def q(value):
                    return (-1 if value < 0 else 1) * int(abs(value) / step + Decimal(".5"))
                for bias in {a} if a == b else {(2*a+b)/3, (a+2*b)/3}:
                    count = q(bias + p) - q(bias)
                    assert row["episode_ids"][j] == f"{build}/{step}/{count*step:.3f}"


def test_censored_failure_and_dedup(panel):
    assert len(panel["episodes"]) == 8
    failed = panel["episodes"]["low_preload/0.005/0.300"]
    assert not failed["passed"] and failed["six_second_rms_nm"] is None
    assert failed["phase_status"]["return"] == "blocked_predecessor" and failed["observed_ticks"] == 48
    assert len(failed["trace_sha256"]) == 3
    assert {i for row in panel["pairs"] for i in row["episode_ids"]} == set(panel["episodes"])


def test_reader_rejects_cross_bias_pair_and_fabricated_success(panel):
    dataset.validate(json.loads(json.dumps(panel)))
    for mutate in ("pair", "label"):
        altered = copy.deepcopy(panel)
        if mutate == "pair":
            altered["pairs"][0]["episode_ids"][0] = altered["pairs"][-1]["episode_ids"][0]
        else:
            altered["episodes"]["low_preload/0.005/0.300"]["passed"] = True
        with pytest.raises(ValueError):
            dataset.validate(altered)
