import hashlib
from decimal import Decimal

import pytest

from projects.manipulator import embodiment_annular_tare_fine as fine


@pytest.mark.parametrize("factors,ordinary,ties", [
    ([1.05, .95], "0.336", "0.338"), ([.95, 1.05], "0.304", "0.306")
])
def test_exact_negative_ties_and_all_open_cells(factors, ordinary, ties):
    build = fine.register([.32, .5], factors)
    cells = build["stationary_bias_cells"]
    assert build["estimates_nm"] == [ordinary, ties]
    special = [c for c in cells if c["estimate_nm"] == ties]
    assert all(c["kind"] == "boundary" for c in special)
    assert {Decimal(c["bias_nm"]) for c in special} == {
        -Decimal(i) / 1000 for i in range(1, 20, 2)
    }
    assert len(cells) == 43
    assert all(c["estimate_nm"] == ordinary for c in cells if c["kind"] == "open_interval")


def test_atomic_case_evidence_preserves_failure_and_determinism(tmp_path, monkeypatch):
    calls = []
    def replay(old, res, ring, ret, factors, estimate):
        calls.append((tuple(factors), estimate))
        return {"passed": estimate != .306}, []
    monkeypatch.setattr(fine.witness, "replay", replay)
    report = fine.report(folder=tmp_path)
    assert len(calls) == len(set(calls)) == 4
    assert report["builds"]["high_preload"]["all_pass"]
    assert not report["all_pass"]
    for name, build in report["builds"].items():
        for estimate, case in build["cases"].items():
            data = (tmp_path / f"annular-fine-{name}-{estimate}.json").read_bytes()
            assert hashlib.sha256(data).hexdigest() == case["checkpoint_sha256"]
    assert fine.report() == report


def test_filtered_replay_keeps_checkpoint_identity_and_censored_aggregate(tmp_path, monkeypatch):
    calls = []
    def replay(old, res, ring, ret, factors, estimate):
        calls.append((factors, estimate))
        return {"passed": True}, []
    monkeypatch.setattr(fine.witness, "replay", replay)
    filtered = fine.report(folder=tmp_path, build_name="low_preload", estimate_nm="0.304")
    assert calls == [([.95, 1.05], .304)]
    assert filtered["all_pass"] is None
    build = filtered["builds"]["low_preload"]
    assert build["all_pass"] is None and build["estimates_nm"] == ["0.304", "0.306"]
    assert build["cases"]["0.304"] == fine.report()["builds"]["low_preload"]["cases"]["0.304"]


@pytest.mark.parametrize("name,reading", [("other", None), (None, "0.304"), ("low_preload", "0.338")])
def test_invalid_filters_block_before_simulation(name, reading, monkeypatch):
    monkeypatch.setattr(fine.witness, "replay", lambda *args: pytest.fail("Unexpected run"))
    with pytest.raises(ValueError):
        fine.report(build_name=name, estimate_nm=reading)
