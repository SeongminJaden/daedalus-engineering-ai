from xml.etree import ElementTree as ET

from scripts.build_project_site import ROOT, render, schedule_view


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
