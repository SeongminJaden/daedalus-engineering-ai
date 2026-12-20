import pytest

from scripts.separator_report import DATA, WEB, LOCAL, records, render, verify, filename


def test_report_and_links():
    rows=records()
    text=render(rows)
    assert text==(DATA/"separator-report.md").read_text()
    for key in WEB+LOCAL:
        assert text.count("]("+filename(key)+")")==1
    with pytest.raises(ValueError,match="archived WEB"):
        verify(rows,b"wrong export")


def test_changed_record_and_replay_rejected(tmp_path,monkeypatch):
    (tmp_path/filename(WEB[0])).write_text("{}")
    with pytest.raises(ValueError,match="Changed record"):
        records(tmp_path)
    monkeypatch.setattr("scripts.separator_probe_transfer.study",lambda: {})
    with pytest.raises(ValueError,match="Replay mismatch"):
        verify(records())
