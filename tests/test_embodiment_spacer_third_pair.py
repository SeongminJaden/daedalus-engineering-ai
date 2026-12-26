import json
from projects.manipulator import embodiment_spacer_third_pair as study


def test_reproducible():
    encoded=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert encoded.encode()==study.ARCHIVE.read_bytes()


def test_development_decision_and_disjoint_targets():
    d=json.loads(study.ARCHIVE.read_bytes())
    parents=study.source.radial.previous.pinned(study.choices.ARCHIVE,study.CHOICE_SHA)
    assert study.freeze(parents)==d["frozen_choice"]
    assert d["frozen_choice"]["decision"]["choice"]=="4.0" and d["frozen_choice"]["decision"]["caps"]["stress_pa"]==87000.
    old=parents["evaluation"]["task"]["goals_mm"]+parents["development"]["body"]["task"]["goals_mm"]
    eligible=[row["pair_mm"] for row in d["roster"] if row["eligible"]]
    assert d["task"]["goals_mm"]==next(iter(eligible),None)
    assert all(mark not in old for pair in eligible for mark in pair)


def test_heldout_witnesses_and_handoffs():
    d=json.loads(study.ARCHIVE.read_bytes())
    for w,case in d["outcomes"].items():
        state=case["release"]
        for leg in case["legs"]:
            if state is None:
                assert leg["status"]=="blocked" and leg["run"] is None
            state=study.control16.terminal(leg,state,16)
        score=d["post_execution_oracle"]["scores"][w]
        measured=[leg["run"]["stress_pa"] for leg in case["legs"] if leg["run"]]
        if measured:
            assert max(measured)==score["observed_peaks"]["stress_pa"]
        if len(measured)<2:
            assert score["status"]!="feasible"
