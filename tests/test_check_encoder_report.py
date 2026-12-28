import pytest

from scripts.check_encoder_report import ROOT, count, report


def test_source_counts_and_wrong_return(tmp_path):
    source = ROOT/"encoder-disk-001.glb"
    assert count(source.read_bytes()) == dict(vertices=49152, triangles=100356)
    with pytest.raises(ValueError, match="Unexpected encoder"):
        report(source)
