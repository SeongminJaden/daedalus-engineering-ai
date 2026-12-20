import json
from projects.manipulator import embodiment_fixture_section_origin_matrix as s


def test_prior_and_new_cells_disjoint_and_complete():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-origin-matrix-v1.json").read_bytes())
    half=s.ref.frozen("embodiment-fixture-section-wall-pair-v1.json",s.SOURCE)
    prev=s.ref.frozen("embodiment-fixture-section-wall-origin-v1.json",s.ORIGIN_SHA)
    ext=s.ref.frozen("embodiment-fixture-section-origin-extension-v1.json",s.EXTENSION_SHA)
    cases={(c["actual_mm"],c["indicated_mm"]):c for c in d["cases"]}
    assert len(cases)==len(d["cases"])==6
    assert [tuple(c) for c in d["new_zero_cells"]]==list(s.MISSING)
    for c in half["cases"]:
        assert cases[c["actual_mm"],c["indicated_mm"]]["half"]==c
    for c in [dict(actual_mm=prev["actual_mm"],**c) for c in prev["cases"]]+ext["cases"]:
        assert (c["actual_mm"],c["indicated_mm"]) not in s.MISSING
        assert cases[c["actual_mm"],c["indicated_mm"]]==c
    assert s.summarize(cases.values())==d["summary"]


def test_failed_dwell_retained_in_summary():
    row=dict(metrics=dict(dwell=dict(first_confirmed_s=None,ever_qualified=False),status="stopped",
                          clip_counts=[1,0],terminal=None))
    ratings=dict(passes=False,lower_margin_nm_rad=-5)
    data=s.summarize([dict(zero=row,half=row,ratings=dict(zero=ratings,half=ratings))])
    for summary in data.values():
        assert summary["total"]==1 and summary["clips"]==1
        assert summary["dwell_pass_count"]==summary["support_pass_count"]==0
        assert summary["latest_confirmed_s"] is None
