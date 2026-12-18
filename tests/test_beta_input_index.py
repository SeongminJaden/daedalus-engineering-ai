import json
import pytest
from scripts.beta_input_index import ROOT, checked, fixtures, index, web_sources


def test_published_matches():
    result = index(web_sources(), fixtures(None))
    assert result == json.loads((ROOT / "beta-input-index-v1.json").read_bytes())
    assert result["repeated_inputs"] == [[617, 619]]
    assert [m["jobs"] for m in result["matches"]] == [[350], [388]]


def test_reject_changed_bytes_and_duplicate_candidates():
    row = next(fixtures(None))
    with pytest.raises(ValueError):
        checked(row, bytes(row["bytes"]))
    with pytest.raises(ValueError):
        index({}, [row, row])
    assert index({2: row["sha256"], 1: row["sha256"]}, [row])["matches"][0]["jobs"] == [1, 2]
