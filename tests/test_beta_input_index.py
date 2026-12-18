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


def test_hub_and_material_source_lineage():
    from hashlib import sha256
    from scripts.prepare_material_spheres import build
    sources = web_sources()
    assert len(sources) == 23 and len(set(sources.values())) == 22
    assert sources[339] == "e5cb81ef3f329405598ac43954c0be5f7fef2d2d827686613b533ff3a84be7a8"
    assert sources[396] == sha256(build()).hexdigest()


def test_preflight_renamed_and_changed_bytes(tmp_path):
    from scripts.beta_input_index import lookup
    path = tmp_path / "renamed.glb"
    sources = web_sources()
    raw = (ROOT / "cable-sweep-001.glb").read_bytes()
    path.write_bytes(raw)
    assert lookup(path, sources)["matching_jobs"] == [617, 619]
    path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    assert lookup(path, sources)["status"] == "no_exact_match"
    path.write_bytes(b"")
    with pytest.raises(ValueError):
        lookup(path, sources)
