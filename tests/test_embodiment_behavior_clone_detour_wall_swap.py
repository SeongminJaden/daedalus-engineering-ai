import json
from pathlib import Path
from projects.manipulator import embodiment_behavior_clone_detour_wall_swap as swap


def test_each_estimate_on_each_fixed_plant():
    data = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-wall-swap-v1.json").read_text())
    matrix = swap.exact.control.matrix
    prior = matrix.load(*swap.SOURCE)
    assert data["lookup_estimates_kg"]["thin"] > .275 > data["lookup_estimates_kg"]["thick"]
    for plant, row in data["cases"].items():
        other = row["crossed_estimate_source"]
        assert {other,plant} == {"thin","thick"}
        run = row["crossed_run"]
        assert run["payload_kg"] == .275
        assert [c["controller_payload_kg"] for c in run["commands"]] == [.25]*2+[data["lookup_estimates_kg"][other]]*23
        assert run["commands"][2]["update_state"] == prior["exact_runs"][plant]["commands"][2]["update_state"]
        assert row["outcomes"]["exact"] == prior["exact_outcomes"][plant]
        assert len(row["common_hold_ticks"]) == min(v["stopping_tick"] for v in row["outcomes"].values())
        for i, tick in enumerate(row["common_hold_ticks"]):
            assert tick["exact"] == prior["paired_ticks"][plant][i]["exact"]
            assert tick[other]["position_error_m"] == run["hold"]["poses"][i+1]["position_error_m"]
