import json
from projects.manipulator import embodiment_fixture_section_adoption_high as s


def test_new_runs_only_at_high_reading(monkeypatch):
    monkeypatch.setattr(s,"simulate",lambda reading,*,phase:(reading,phase))
    assert [s.high(p) for p in (0.,.5)]==[(5.92,0.),(5.92,.5)]


def test_frozen_pairs_and_full_summaries():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-adoption-high-v1.json").read_bytes())
    controls=[s.ref.frozen("embodiment-fixture-section-adoption-zero-v1.json",s.ZERO_SHA),
              s.ref.frozen("embodiment-fixture-section-adoption-transfer-v1.json",s.HALF_SHA)]
    assert len(d["cases"])==6
    for phase,archive in zip((0.,.5),controls,strict=True):
        for r in archive["cases"]:
            assert dict(r,velocity_phase=phase) in d["cases"]
    for case in d["cases"]:
        assert case["same_prefix_and_fit_verified"]
        assert case["three_updates"]["prefix_sha256"]==case["four_updates"]["prefix_sha256"]
    for k in ("three","four"):
        assert d["summary"][k]==s.summarize(d["cases"],k=="three")
