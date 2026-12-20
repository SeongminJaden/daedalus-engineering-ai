import json

from projects.manipulator import embodiment_fixture_section_ramp_phases as s


def test_windows_partition_all_plant_samples_without_boundary_overlap():
    assert [tick for _, start, end in s.PHASES for tick in range(start,end)] == list(range(768))
    assert s.PHASES[1][1:] == (2*49,2*53)
    assert s.PHASES[-1][1] == 2*192


def test_phase_envelopes_recover_frozen_full_trace_and_prefix_bound():
    old = s.ref.frozen("embodiment-fixture-section-ramp-v1.json", s.RAMP_SHA)
    data = json.loads((s.ref.ROOT/"embodiment-fixture-section-ramp-phases-v1.json").read_bytes())
    for label, phases in data["cases"].items():
        whole = old[label]["structure"]
        assert max(r["minimum_nm_rad"] for r in phases.values()) == whole["minimum_nm_rad"]
        for metric, peak in whole["peaks"].items():
            assert max((r["peaks"][metric] for r in phases.values()), key=lambda p:p["displacement_m"]) == peak
            for key, start, end in s.PHASES:
                assert start <= phases[key]["peaks"][metric]["tick"] < end
    prefix = data["cases"]["immediate"]["before_fit"]
    assert prefix == data["cases"]["ramp"]["before_fit"]
    assert data["fixed_prefix_minimum_nm_rad"] == prefix["minimum_nm_rad"]
    assert data["adoption_alone_ruled_out_at_specified_support"] == (prefix["peaks"]["specified_support"]["displacement_m"] > data["budget_m"])
