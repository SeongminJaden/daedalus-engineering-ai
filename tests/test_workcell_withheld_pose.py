import json
from scripts.workcell_ring_center import ROOT
from scripts.workcell_withheld_pose import study


def test_ambiguous_marker_and_native_contact_cost():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-withheld-pose-400.json").read_bytes())
    assert doc["mismatch_um"] > doc["limit_um"]
    assert doc["event"] == {"angle_deg":75,"phase_px":[.21875,-.34375]}
    rigid, slip = [[r for r in doc["rows"] if r["mode"]==k] for k in ("rigid","slip")]
    assert [r["candidate"] for r in slip] == ["baseline","omit_1","omit_2"]
    assert [r["unchecked_contacts"] for r in slip] == [36,24,36]
    for row in rigid:
        assert row["min_gap_um"] > 10
        assert row["unchecked_contacts"] == 0
        assert row["decisions"]["corrected"]["accepted_trays"] == [0,1,2,3]
    for row in slip:
        assert row["min_gap_um"] < 0
        assert all(not v["accepted_trays"] for v in row["decisions"].values())
    assert [len(r["decisions"]["export"]["accepted_trays"]) for r in rigid] == [2,2,1]
