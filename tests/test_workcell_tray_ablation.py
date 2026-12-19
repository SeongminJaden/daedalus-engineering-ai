import json

from scripts.workcell_tray_ablation import ROOT, classify, study


def test_combined_only_excludes_existing_failures_and_preserves_recovery():
    r = classify([{"blocked":b} for b in ([1,3],[4],[5],[1,4,5,7])])
    assert r["combined_only"] == [7]
    assert r["recovered"] == [3]


def test_identity_is_clear_in_every_control():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    assert len(report["cases"]) == 40
    for row in report["cases"]:
        assert row["visual"] == row["source"]
        assert not any(row["source"]["blocked"].values())


def test_archived_cases_match_prior_replay_and_separate_existing_blocks():
    archive = json.loads((ROOT/"workcell-tray-ablation-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-tray-replay-v1.json").read_bytes())
    assert archive["visual_sha256"] == prior["visual_sha256"]
    interactions = set()
    for row,ref in zip(archive["cases"],prior["cases"],strict=True):
        assert row["witness_index"] == ref["witness_index"]
        assert not any(row["source"]["blocked"].values())
        b = row["visual"]["blocked"]
        assert b["combined"] == ref["visual"]["blocked"]
        if len(b["combined"]) == 4:
            assert b["baseline"] == b["combined"]
        for t in row["visual"]["combined_only"]:
            interactions.add((ref["tray"],tuple(ref["markers"]),t))
    assert len(interactions) == 6
