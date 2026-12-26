import json
from pathlib import Path

import pytest

from scripts import compact_web_animation_keys as study
from scripts.prepare_animated_slide import encode, parse

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_compaction_reproduces_and_compares_equal_baselines():
    report = study.audit()
    assert report == json.loads((ROOT / "web-compact-animation-v1.json").read_text())
    rows = {r["keys_per_track"]: r for r in report["rows"]}
    assert rows[3]["bytes_saved"] == 56 and not rows[3]["passes"]
    assert rows[4]["bytes_saved"] == 28 and not rows[4]["passes"]
    assert rows[5]["passes"] and rows[5]["bytes_saved"] == 0


def test_compaction_preserves_geometry_and_tracks_and_rejects_extensions():
    source, _ = study.keys.bank.choose.export.candidate()
    bank = study.keys.bank.build(source, 12)
    compacted = study.compact(bank)
    assert study.geometry_signature(compacted) == study.geometry_signature(bank)
    original, result = study.keys.tracks(bank), study.keys.tracks(compacted)
    assert all(study.keys.deviation(original[n], result[n])["max_error_mm"] == 0 for n in original)
    assert study.compact(compacted) == compacted
    doc, data = parse(bank)
    doc["extensionsUsed"] = ["EXT_unknown"]
    with pytest.raises(ValueError):
        study.compact(encode(doc, data))
