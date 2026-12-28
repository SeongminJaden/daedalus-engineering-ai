from decimal import Decimal

import pytest

from projects.manipulator import embodiment_annular_tare_transfer as transfer


def test_opposite_corner_signed_quantization():
    cells, estimates = transfer.register([.32, .5])
    assert estimates == ["0.300", "0.305"]
    assert {cell["difference"] for cell in cells} == {60, 61}
    for cell in cells:
        bias = (Decimal(cell["bias_nm"]) if cell["kind"] == "boundary" else
                sum(map(Decimal, cell["bounds_nm"])) / 2)
        def quantize(raw):
            sign = -1 if raw < 0 else 1
            return sign * int(abs(raw) / Decimal(".005") + Decimal(".5"))
        assert cell["unloaded"] == quantize(bias)
        assert cell["loaded"] == quantize(bias + Decimal(".304"))
    with pytest.raises(ValueError):
        transfer.register([.4, .5])


def test_both_estimates_run_independently_after_first_failure(monkeypatch):
    calls = []
    def stub(old, res, ring, ret, factors, estimate):
        calls.append((factors, estimate, res["start_sha256"]))
        return {"passed": estimate == .305}, []
    monkeypatch.setattr(transfer.witness, "replay", stub)
    report = transfer.report()
    assert calls == [([.95, 1.05], e, report["start_sha256"]) for e in (.300, .305)]
    assert not report["all_pass"]
    assert report["cases"]["0.305"]["passed"]


def test_original_witness_report_contract(monkeypatch):
    study = transfer.witness
    archived = study.io.read(study.io.ROOT, *transfer.SOURCE)
    def cached(old, res, ring, ret, factors, estimate):
        assert factors == [1.05, .95] and estimate == .345
        extra = [(n, h) for n, h in archived["sources"].items()
                 if n not in {study.SOURCE[0], study.drift.REPEAT[0], study.drift.RESOLUTION[0],
                              study.route.prior.previous.returning.ARC[0], study.repeat.returning.accounting.RETURN[0]}]
        return archived["result"], extra
    monkeypatch.setattr(study, "replay", cached)
    assert study.report() == archived
