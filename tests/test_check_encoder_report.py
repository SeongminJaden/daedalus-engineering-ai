import pytest

from scripts.check_encoder_report import ROOT, count, mismatches, report


def test_source_counts_and_wrong_return(tmp_path):
    source = ROOT/"encoder-disk-001.glb"
    assert count(source.read_bytes()) == dict(vertices=49152, triangles=100356)
    with pytest.raises(ValueError, match="Unexpected encoder"):
        report(source)


def test_partial_display_fix():
    reference = dict(returned=dict(vertices=20254), reduction_pct=58.79313151041667)
    fixed = [20254, 58.8, 20254, 58.8, 20254]
    old = [-1, 100, -1, 100, 20254]
    assert mismatches(reference, fixed, fixed) == []
    assert mismatches(reference, fixed, old) == [
        "pdf.chart", "pdf.chart_pct", "pdf.summary", "pdf.summary_pct"]
    assert mismatches(reference, fixed[:-1]+[-1], fixed) == ["web.qa"]
