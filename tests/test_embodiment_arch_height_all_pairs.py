from collections import Counter
import json

from projects.manipulator import embodiment_arch_height_all_pairs as screen


def saved():
    path = screen.height.baseline.local.base.fixed.bc.ROOT / "embodiment-arch-height-all-pairs-v1.json"
    return path.read_bytes()


def test_exact_regeneration():
    assert (json.dumps(screen.study(),indent=2,allow_nan=False)+"\n").encode() == saved()


def test_each_original_and_candidate_witness():
    data = json.loads(saved())
    fixed = screen.height.baseline.local.base.fixed
    original = fixed.load(*screen.height.SOURCE)
    heights = fixed.load(*screen.HEIGHT)
    selected, = (t for t in heights["trials"] if t["height_mm"] == data["candidate_height_mm"])
    counts = Counter()
    assert len(data["poses"]) == 84 and data["poses"].keys() == original["poses"].keys()
    for key, pairs in data["poses"].items():
        assert len({tuple(p["pair"]) for p in pairs}) == 10
        for p, old in zip(pairs,original["poses"][key]["pairs"],strict=True):
            assert old == {"pair":p["pair"], **p["baseline"]}
            if p["pair"] == list(screen.height.PAIR):
                assert p["candidate"] == selected["poses"][key]
            if "base_column" not in p["pair"]:
                assert p["baseline"] == p["candidate"]
            counts[p["baseline"]["status"]+"_to_"+p["candidate"]["status"]] += 1
    assert dict(counts) == data["transition_counts"]
