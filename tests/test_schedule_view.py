from xml.etree import ElementTree as ET

from scripts.build_project_site import ROOT, TRANSFER_FILE, render, schedule_view, transfer_view


def test_rendered_schedule_coverage_and_sources():
    fragment = schedule_view()
    assert fragment in render()
    assert "24 of 24 simulated development conditions passed" in fragment
    assert "39,843 N·m/rad at station 01 and 318,179 N·m/rad at station 02" in fragment
    groups = ET.fromstring(f"<div>{fragment}</div>").findall("details")
    assert len(groups) == 6
    for group, count in zip(groups, [4] * 6, strict=True):
        rows = group.findall(".//tbody/tr")
        assert len(rows) == 4
        assert sum(r.find("td").text == "Not simulated" for r in rows) == 4-count
        for link in group.findall(".//a"):
            assert (ROOT / "docs/physical_ai" / link.get("href").split("/")[-1]).is_file()
    assert fragment.count("Pass · Selection") == 2
    assert fragment.count("Pass · Follow-up") == 2


def test_wall_selection_examples_match_frozen_evidence():
    from projects.manipulator.embodiment_wall_profile_selector import checkpoint, select

    section = render().split('id="wall-selection"', 1)[1]
    table = ET.fromstring("<table" + section.split("<table", 1)[1].split("</table>", 1)[0] + "</table>")
    rows = table.findall("tbody/tr")
    assert len(rows) == 6
    evidence = checkpoint()
    for row in rows:
        margin, peak, rms, wall, mass = [cell.text for cell in row.findall("td")]
        report = select(evidence, min_stiffness_margin_nm_rad=float(margin.replace(",", "")),
                        max_displacement_um=float(peak), max_tracking_rms_mm=float(rms))
        if report["status"] == "infeasible":
            assert (wall, mass) == ("Infeasible", "—")
        else:
            assert report["selected_wall_mm"] == [float(wall)]
            selected = next(c for c in report["candidates"] if c["wall_mm"] == float(wall))
            assert mass == f'{selected["forearm_mass_kg"]*1000:.2f}'


def test_tolerance_example_distinguishes_nominal_and_endpoint():
    from projects.manipulator.embodiment_wall_profile_tolerance import extra, select, single

    section = render().split('id="wall-tolerance"', 1)[1].split("<script", 1)[0]
    evidence = single.checkpoint()
    report = select(evidence)
    assert report["status"] == "unknown" and "minimum unresolved" in section
    assert report["lightest_verified_scenarios"] == [{"nominal_wall_mm": 5.96, "tolerance_mm": .02}]
    updated = select(evidence, supplement=extra.checkpoint())
    assert updated["selected_scenarios"] == report["lightest_verified_scenarios"]
    observed = updated["candidates"][0]["constraints"]["effective_margin_nm_rad"]["worst_observed"]
    assert f"{observed:,.0f} N·m/rad" in section and "5.96 ± 0.02 mm" in section
    case, = select(evidence, [(5.96, .02)], min_stiffness_margin_nm_rad=42000)["candidates"]
    assert [s["status"] for s in case["samples"]] == ["infeasible", "feasible", "feasible"]
    margin = case["constraints"]["effective_margin_nm_rad"]["worst_observed"]
    assert f"{margin:,.0f} N·m/rad" in section


def test_transfer_section_matches_protocol():
    import json

    path = ROOT / "docs/physical_ai/embodiment-wall-profile-transfer-protocol-v1.json"
    protocol = json.loads(path.read_bytes())
    section = render().split('id="transfer-protocol"', 1)[1].split("<script", 1)[0]
    assert path.name in section
    assert len(protocol["evaluation_cells_per_target"]) == 12 and "12 simulations" in section
    assert len(protocol["task_audit"]["tasks"]) == 4
    assert protocol["task_audit"]["eligible_unused_targets"] == []
    assert protocol["transfer_execution"]["executed_cases"] == 0
    fixture = ROOT / "docs/physical_ai/embodiment-transfer-fixture-v1.json"
    registration = json.loads(fixture.read_bytes())
    assert fixture.name in section
    assert registration["assignment"]["total_assigned"] == 24
    assert registration["assignment"]["executed_cases"] == 0
    qualification = ROOT / "docs/physical_ai/embodiment-transfer-qualification-v1.json"
    result = json.loads(qualification.read_bytes())
    assert qualification.name in section and result["kinematically_eligible_cases"] == 24
    assert result["controller_cases_executed"] == 0
    assert [task["solved_knots"] for task in result["tasks"]] == [13, 13]
    commands = ROOT / "docs/physical_ai/embodiment-transfer-commands-v1.json"
    screen = json.loads(commands.read_bytes())
    assert commands.name in section and screen["eligible_cases"] == 24
    assert screen["controller_cases_executed"] == 0
    peak = max(abs(j["signed_peak_nm"]) for station in screen["stations"]
               for wall in station["physical_load_screens"] for load in wall["loads"]
               for j in load["joint_peaks"] if j["joint"] == "j2_shoulder")
    assert f"{peak:.4f} N·m" in section
    archive = ROOT / "docs/physical_ai" / TRANSFER_FILE
    result = json.loads(archive.read_bytes())
    fragment = transfer_view()
    assert archive.name in section and fragment in section
    rows = ET.fromstring(f"<div>{fragment}</div>").findall(".//tbody/tr")
    assert len(rows) == len(result["cases"])
    for row, case in zip(rows, result["cases"], strict=True):
        assert row.find("th").text == case["task_id"].split("-")[-1]
        assert row.findall("td")[-1].text == case["status"].title()
    pending = sum(r["status"] == "unexecuted" for r in result["roster"])
    assert f"{pending} remain untested" in fragment
